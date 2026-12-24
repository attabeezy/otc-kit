"""Record model calls made by existing code, and replay them offline.

The code under test builds its own client (for example `openai.OpenAI(...)` inside the function).
`patch_client(module, "OpenAI", wrap)` swaps the constructor for the duration of a run, so every
client the code builds is wrapped in a recording client. Each item run produces one JSONL record
(format: docs/RECORD_FORMAT.md) with the requests, normalised responses, latency and the outcome.

Replay clients serve responses from saved records keyed by a hash of the request, so parity reports
and tests run with no key and no network. A replay miss raises; it never falls through to a network
call.
"""

from __future__ import annotations

import contextlib
import contextvars
import hashlib
import json
import re
import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from o2c.provenance import utc_now

RECORD_VERSION = 1

# Redaction patterns for API keys and tokens.
_REDACTIONS = [
    ("anthropic_key", re.compile(r"sk-ant-[A-Za-z0-9_-]+")),
    ("openrouter_key", re.compile(r"sk-or-[A-Za-z0-9_-]+")),
    ("openai_key", re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("github_token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
]
_DROP_REQUEST_KEYS = {"api_key", "extra_headers", "timeout"}


def redact(text: str, home: str | None = None) -> str:
    for kind, pat in _REDACTIONS:
        text = pat.sub(f"[REDACTED:{kind}]", text)
    home = home if home is not None else str(Path.home())
    if home and home != "/":
        text = text.replace(home, "[REDACTED:home]")
    return text


def _jsonable(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    if hasattr(obj, "model_dump"):
        return _jsonable(obj.model_dump())
    if hasattr(obj, "__dict__"):
        return _jsonable(vars(obj))
    return repr(obj)


def clean_request(kwargs: dict) -> dict:
    return _jsonable({k: v for k, v in kwargs.items() if k not in _DROP_REQUEST_KEYS})


def request_hash(request: dict) -> str:
    canon = json.dumps(clean_request(request), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode()).hexdigest()


# ---- response normalisation ---------------------------------------------------------------

OPENAI_STOP = {
    "stop": "end_turn",
    "length": "max_tokens",
    "tool_calls": "tool_use",
    "function_call": "tool_use",
    "content_filter": "refusal",
}


def _get(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def normalize_openai(resp: Any) -> dict:
    """Normalise an OpenAI-style chat completion (SDK object or dict)."""
    choices = _get(resp, "choices") or []
    choice = choices[0] if choices else None
    message = _get(choice, "message") if choice is not None else None
    text = _get(message, "content") if message is not None else None
    finish = _get(choice, "finish_reason") if choice is not None else None
    usage = _get(resp, "usage")
    prompt = _get(usage, "prompt_tokens", 0) or 0
    details = _get(usage, "prompt_tokens_details")
    cached = (_get(details, "cached_tokens", 0) or 0) if details is not None else 0
    return {
        "text": text if text is not None else "",
        "stop_reason": OPENAI_STOP.get(finish, finish or "unknown"),
        "raw_stop": finish,
        "content_types": ["text"] if text else [],
        "usage": {
            "input_tokens": prompt - cached,
            "output_tokens": _get(usage, "completion_tokens", 0) or 0,
            "cache_read_input_tokens": cached,
            "cache_creation_input_tokens": 0,
        },
        "provider_cost_usd": _get(usage, "cost"),
        "model": _get(resp, "model"),
    }


def normalize_anthropic(msg: Any) -> dict:
    """Normalise a Claude Messages API response (SDK object or dict). Reads blocks by type."""
    blocks = _get(msg, "content") or []
    types = [_get(b, "type") for b in blocks]
    text = "".join(_get(b, "text", "") or "" for b in blocks if _get(b, "type") == "text")
    usage = _get(msg, "usage")
    stop = _get(msg, "stop_reason")
    details = _get(msg, "stop_details")
    return {
        "text": text,
        "stop_reason": stop or "unknown",
        "raw_stop": stop,
        "stop_details": _jsonable(details) if details is not None else None,
        "content_types": types,
        "usage": {
            "input_tokens": _get(usage, "input_tokens", 0) or 0,
            "output_tokens": _get(usage, "output_tokens", 0) or 0,
            "cache_read_input_tokens": _get(usage, "cache_read_input_tokens", 0) or 0,
            "cache_creation_input_tokens": _get(usage, "cache_creation_input_tokens", 0) or 0,
        },
        "provider_cost_usd": None,
        "model": _get(msg, "model"),
    }


# ---- recording --------------------------------------------------------------------------

_current_calls: contextvars.ContextVar[list | None] = contextvars.ContextVar(
    "o2c_current_calls", default=None
)


def _record_call(provider: str, request: dict, fn: Callable[[], Any], normalize) -> Any:
    sink = _current_calls.get()
    t0 = time.perf_counter()
    entry: dict[str, Any] = {
        "provider": provider,
        "request": clean_request(request),
        "request_sha256": request_hash(request),
    }
    try:
        resp = fn()
    except Exception as e:
        entry.update(
            latency_s=time.perf_counter() - t0, response=None, error=f"{type(e).__name__}: {e}"
        )
        if sink is not None:
            sink.append(entry)
        raise
    entry.update(latency_s=time.perf_counter() - t0, response=normalize(resp), error=None)
    if sink is not None:
        sink.append(entry)
    return resp


class _Completions:
    def __init__(self, inner: Any, provider: str):
        self._inner, self._provider = inner, provider

    def create(self, **kwargs: Any) -> Any:
        return _record_call(
            self._provider, kwargs, lambda: self._inner.create(**kwargs), normalize_openai
        )


class RecordingOpenAIClient:
    """Wraps an OpenAI-compatible client; records chat.completions.create calls."""

    def __init__(self, inner: Any, provider: str = "openrouter"):
        self._inner = inner
        self.chat = SimpleNamespace(completions=_Completions(inner.chat.completions, provider))


class _Messages:
    def __init__(self, inner: Any):
        self._inner = inner

    def create(self, **kwargs: Any) -> Any:
        return _record_call(
            "anthropic", kwargs, lambda: self._inner.create(**kwargs), normalize_anthropic
        )


class RecordingAnthropicClient:
    """Wraps an anthropic.Anthropic client; records messages.create calls."""

    def __init__(self, inner: Any):
        self._inner = inner
        self.messages = _Messages(inner.messages)


@contextlib.contextmanager
def patch_client(module: Any, attr: str, wrap: Callable[[Any], Any]) -> Iterator[None]:
    """Replace module.attr (a client class) so each constructed client is passed through wrap."""
    original = getattr(module, attr)

    def factory(*args: Any, **kwargs: Any) -> Any:
        return wrap(original(*args, **kwargs))

    setattr(module, attr, factory)
    try:
        yield
    finally:
        setattr(module, attr, original)


@contextlib.contextmanager
def replace_client(module: Any, attr: str, factory: Callable[..., Any]) -> Iterator[None]:
    """Replace module.attr (a client class) with factory; the original is never constructed."""
    original = getattr(module, attr)
    setattr(module, attr, factory)
    try:
        yield
    finally:
        setattr(module, attr, original)


# ---- replay -----------------------------------------------------------------------------


class ReplayMiss(KeyError):
    pass


def _index(records: Iterable[dict], provider: str) -> dict[str, list[dict]]:
    idx: dict[str, list[dict]] = {}
    for rec in records:
        for call in rec.get("calls", []):
            if call["provider"] == provider and call.get("response") is not None:
                idx.setdefault(call["request_sha256"], []).append(call["response"])
    return idx


class ReplayOpenAIClient:
    """Serves recorded OpenAI-style responses by request hash. Never touches the network."""

    def __init__(self, records: Iterable[dict], provider: str = "openrouter"):
        self._idx = _index(records, provider)
        outer = self

        class _C:
            def create(self, **kwargs: Any) -> Any:
                return outer._serve(kwargs)

        self.chat = SimpleNamespace(completions=_C())

    def _serve(self, kwargs: dict) -> Any:
        h = request_hash(kwargs)
        if not self._idx.get(h):
            raise ReplayMiss(h)
        r = self._idx[h].pop(0)
        finish = r.get("raw_stop")
        u = r["usage"]
        return SimpleNamespace(
            model=r.get("model"),
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=r["text"], tool_calls=None),
                    finish_reason=finish,
                )
            ],
            usage=SimpleNamespace(
                prompt_tokens=u["input_tokens"] + u["cache_read_input_tokens"],
                completion_tokens=u["output_tokens"],
                prompt_tokens_details=SimpleNamespace(cached_tokens=u["cache_read_input_tokens"]),
                cost=r.get("provider_cost_usd"),
            ),
        )


class ReplayAnthropicClient:
    """Serves recorded Claude responses by request hash. Never touches the network."""

    def __init__(self, records: Iterable[dict]):
        self._idx = _index(records, "anthropic")
        outer = self

        class _M:
            def create(self, **kwargs: Any) -> Any:
                return outer._serve(kwargs)

        self.messages = _M()

    def _serve(self, kwargs: dict) -> Any:
        h = request_hash(kwargs)
        if not self._idx.get(h):
            raise ReplayMiss(h)
        r = self._idx[h].pop(0)
        blocks = []
        for t in r["content_types"]:
            if t == "text":
                blocks.append(SimpleNamespace(type="text", text=r["text"]))
            elif t == "thinking":
                blocks.append(SimpleNamespace(type="thinking", thinking="", signature="replay"))
            else:
                blocks.append(SimpleNamespace(type=t))
        details = r.get("stop_details")
        return SimpleNamespace(
            model=r.get("model"),
            content=blocks,
            stop_reason=r["raw_stop"],
            stop_details=SimpleNamespace(**details) if details else None,
            usage=SimpleNamespace(**r["usage"]),
        )


# ---- item runs --------------------------------------------------------------------------


@dataclass
class RunMeta:
    sweep_id: str
    arm: str
    rep: int = 0
    extra: dict = field(default_factory=dict)


def run_item(
    item_id: str,
    fn: Callable[[], Any],
    meta: RunMeta,
    grade: Callable[[Any], dict] | None = None,
) -> dict:
    """Run fn() for one input item, capturing every model call it makes."""
    calls: list[dict] = []
    token = _current_calls.set(calls)
    t0 = time.perf_counter()
    try:
        output = fn()
        error = error_type = None
    except Exception as e:
        output, error, error_type = None, f"{type(e).__name__}: {e}", type(e).__name__
    finally:
        _current_calls.reset(token)
    record = {
        "v": RECORD_VERSION,
        "kind": "item",
        "sweep_id": meta.sweep_id,
        "arm": meta.arm,
        "rep": meta.rep,
        "item_id": item_id,
        "ts": utc_now().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "wall_s": time.perf_counter() - t0,
        "calls": calls,
        "output": _jsonable(output),
        "error": error,
        "error_type": error_type,
        "grade": None,
        **({"meta": meta.extra} if meta.extra else {}),
    }
    if grade is not None:
        record["grade"] = _jsonable(grade(output))
    return record


class JsonlSink:
    """Append records to a JSONL file after redaction."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, record: dict) -> None:
        line = redact(json.dumps(record, sort_keys=True, ensure_ascii=False))
        with self.path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")


def load_records(path: Path) -> list[dict]:
    with Path(path).open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
