"""ibn-llm case study: arms, subject loading, grading and the arm runner.

The code under test is ibn-llm's `translate_intent` (src/parser/intent_parser.py) at a git ref of
the clone. The runner materialises that one file at the arm's ref into a temporary directory and
imports it, so several refs can be compared without checking branches out. Grading uses
ibn-llm's own `parser.semantic_evaluator` from the clone's working tree (identical on all
three refs).

Modes:
- replay: serve responses from saved records (no key, no network). Default.
- live: real API calls. Only from scripts/run_ibn_arm.py with --live; checks the ledger cap first
  and writes a ledger row afterwards. Not run in this session (live runs not approved).
"""

from __future__ import annotations

import contextlib
import importlib.util
import inspect
import json
import subprocess
import sys
import tempfile
import types
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from o2c.capture import (
    JsonlSink,
    RecordingAnthropicClient,
    RecordingOpenAIClient,
    ReplayAnthropicClient,
    ReplayOpenAIClient,
    RunMeta,
    replace_client,
    run_item,
)
from o2c.parity import arm_metrics
from o2c.provenance import REPO_ROOT

INPUTS = REPO_ROOT / "case-studies" / "ibn-llm" / "inputs" / "intents.jsonl"


@dataclass(frozen=True)
class Arm:
    arm_id: str
    case: str  # vendor | native
    ref: str  # git ref in the ibn-llm clone
    code: str  # old (OpenAI SDK + OpenRouter) | new (native Anthropic)
    provider: str  # openrouter | anthropic
    model: str  # model ID as sent
    purpose: str


ARMS: dict[str, Arm] = {
    a.arm_id: a
    for a in [
        Arm(
            "V1_openai_source",
            "vendor",
            "o2c/test-openai-source-model",
            "old",
            "openrouter",
            "openai/gpt-4.1-nano",
            "OpenAI source model via OpenRouter on a branch configured for the test (baseline)",
        ),
        Arm(
            "V2_haiku55_native",
            "vendor",
            "o2c/native-anthropic",
            "new",
            "anthropic",
            "claude-haiku-5-5",
            "Migrated code, Claude Haiku 5.5. Same configuration as N3: run once, used twice",
        ),
        Arm(
            "V3_sonnet55_native",
            "vendor",
            "o2c/native-anthropic",
            "new",
            "anthropic",
            "claude-sonnet-5-5",
            "Migrated code, Claude Sonnet 5.5 (final comparison model)",
        ),
        Arm(
            "N1_old_route_haiku45",
            "native",
            "master",
            "old",
            "openrouter",
            "anthropic/claude-haiku-4.5",
            "Old code, old route: Haiku 4.5 through OpenRouter (baseline)",
        ),
        Arm(
            "N2_new_code_haiku45",
            "native",
            "o2c/native-anthropic",
            "new",
            "anthropic",
            "claude-haiku-4-5",
            "New code, same model on the native API: isolates the code and route change",
        ),
        Arm(
            "N3_new_code_haiku55",
            "native",
            "o2c/native-anthropic",
            "new",
            "anthropic",
            "claude-haiku-5-5",
            "New code, current Haiku: isolates the model change (N2 vs N3)",
        ),
        Arm(
            "U0_unaided_haiku45",
            "native",
            "HEAD",
            "new",
            "anthropic",
            "claude-haiku-4-5",
            "Unaided baseline: Claude Code's own migration (no Skill), Haiku 4.5, compare with N2",
        ),
        Arm(
            "U1_skill_haiku45",
            "native",
            "HEAD",
            "new",
            "anthropic",
            "claude-haiku-4-5",
            "Unaided baseline: Claude Code's migration with the Skill, Haiku 4.5, compare with N2",
        ),
    ]
}
SHARED_CONFIG = {"V2_haiku55_native": "N3_new_code_haiku55"}


def load_items(path: Path = INPUTS, headline_only: bool = False) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        items = [json.loads(line) for line in f if line.strip()]
    return [it for it in items if it["headline"]] if headline_only else items


@contextlib.contextmanager
def _no_dotenv():
    """The subject calls load_dotenv() at import time. The kit loads its own .env only in the live
    entry point; the subject must not read any other .env. Restores sys.modules afterwards."""
    saved = sys.modules.get("dotenv")
    sys.modules["dotenv"] = types.SimpleNamespace(load_dotenv=lambda *a, **k: None)
    try:
        yield
    finally:
        if saved is None:
            sys.modules.pop("dotenv", None)
        else:
            sys.modules["dotenv"] = saved


def load_subject_module(clone: Path, ref: str, name: str | None = None) -> types.ModuleType:
    """Import src/parser/intent_parser.py as it is at `ref` in the clone."""
    source = subprocess.run(
        ["git", "-C", str(clone), "show", f"{ref}:src/parser/intent_parser.py"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    tmp = Path(tempfile.mkdtemp(prefix="o2c-ibn-"))
    path = tmp / "intent_parser.py"
    path.write_text(source, encoding="utf-8")
    mod_name = name or f"ibn_intent_parser_{abs(hash(ref))}"
    spec = importlib.util.spec_from_file_location(mod_name, path)
    module = importlib.util.module_from_spec(spec)
    with _no_dotenv():
        spec.loader.exec_module(module)
    return module


def load_grader(clone: Path) -> Callable[[dict, Any], dict]:
    """Return grade(item, output) using ibn-llm's own semantic evaluator."""
    src = str(Path(clone) / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    from parser.semantic_evaluator import evaluate_translation_semantics

    def grade(item: dict, output: Any) -> dict:
        if not isinstance(output, dict):
            return {"correct": False, "reason": "no output"}
        res = evaluate_translation_semantics(output, item["expected"], item["controller"])
        return {
            "correct": bool(res.semantic_equivalence or res.raw_exact_match),
            "semantic_equivalence": res.semantic_equivalence,
            "raw_exact_match": res.raw_exact_match,
            "error_type": res.error_type,
        }

    return grade


def classify(record: dict) -> dict:
    """ibn-llm outcome classes, from translate_intent's error messages."""
    err = record.get("error") or ""
    call_error = any(c.get("error") for c in record.get("calls", []))
    if record.get("error") is None and record.get("output") is not None:
        return {"parsed": True, "schema_valid": True, "call_error": call_error}
    if "failed schema validation" in err:
        return {"parsed": True, "schema_valid": False, "call_error": call_error}
    return {"parsed": False, "schema_valid": False, "call_error": call_error}


def run_arm(
    arm: Arm,
    module: types.ModuleType,
    items: Iterable[dict],
    reps: int,
    sweep_id: str,
    sink: JsonlSink,
    grade: Callable[[dict, Any], dict] | None,
    client_factory: Callable[..., Any],
    stop_usd: float | None = None,
) -> int:
    """Run translate_intent for every item and repetition, recording every call.

    stop_usd: hard stop. Once the recorded cost of this run reaches it, no further item starts.

    client_factory replaces the client class the subject constructs (openai.OpenAI for old code,
    anthropic.Anthropic for new code): live_factory() or replay_factory().
    """
    target = (module.openai, "OpenAI") if arm.code == "old" else (module.anthropic, "Anthropic")
    takes_model = "model" in inspect.signature(module.translate_intent).parameters
    n = 0
    spent = 0.0
    items = list(items)
    with replace_client(target[0], target[1], client_factory):
        for rep in range(reps):
            if stop_usd is not None and spent >= stop_usd:
                break
            meta = RunMeta(sweep_id, arm.arm_id, rep, {"model": arm.model, "ref": arm.ref})
            for item in items:
                if stop_usd is not None and spent >= stop_usd:
                    break

                def call(item: dict = item) -> Any:
                    if arm.code == "old" or not takes_model:
                        return module.translate_intent(
                            item["intent"], controller=item["controller"]
                        )
                    return module.translate_intent(
                        item["intent"], controller=item["controller"], model=arm.model
                    )

                rec = run_item(
                    item["item_id"],
                    call,
                    meta,
                    grade=(lambda out, item=item: grade(item, out)) if grade else None,
                )
                sink.write(rec)
                n += 1
                if stop_usd is not None:
                    spent += arm_metrics([rec], classify)[0].cost_usd
    if stop_usd is not None and spent >= stop_usd:
        print(f"hard stop: ${spent:.4f} reached the ${stop_usd:.4f} limit after {n} item runs")
    return n


def live_factory(arm: Arm, module: types.ModuleType) -> Callable[..., Any]:
    """Real client wrapped in a recording client. Used only by the --live entry point."""
    if arm.code == "old":
        real = module.openai.OpenAI
        return lambda *a, **kw: RecordingOpenAIClient(real(*a, **kw), arm.provider)
    real = module.anthropic.Anthropic
    return lambda *a, **kw: RecordingAnthropicClient(real(*a, **kw))


def replay_factory(arm: Arm, records: list[dict]) -> Callable[..., Any]:
    """Replay client (recorded responses only) wrapped in a recording client."""
    if arm.code == "old":
        client = ReplayOpenAIClient(records, arm.provider)
        return lambda *a, **kw: RecordingOpenAIClient(client, arm.provider)
    replay = ReplayAnthropicClient(records)
    return lambda *a, **kw: RecordingAnthropicClient(replay)
