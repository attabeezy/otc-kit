"""Deterministic rules for the simple parts of an OpenAI-style to Claude migration.

For every call site and client the scanner finds, the rules sort the work into three kinds:

- auto: a mechanical source edit with one correct answer (rename a keyword, drop a parameter
  the target rejects, move a literal system message, rewrite a response field);
- assist: needs judgement, left to Claude guided by the Skill (response_format, tools,
  streaming, dynamic models, responses that leave the function);
- stop: a stop-and-ask condition from the spec (no equivalent parameter, no test covers the
  changed path).

Each action cites its row in skills/openai-to-claude/references/mapping.md. Edits work on byte
offsets from the ast, so code the rules do not touch keeps its formatting and comments.
`apply_source` changes a file only when it has no stop item, every client in it converts and (unless
`allow_partial`) no assist item is open, so the written file is complete for the rules' scope.
"""

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from o2c.scanner import CallSite, ClientSite, _ModuleScanner, iter_python_files

DEFAULT_MAX_TOKENS = 4096
DROP_PARAMS = {
    "temperature": (
        6,
        "anthropic SDK 2.x messages.create has no temperature argument; non-default values "
        "are also rejected on Haiku 5.5 and Sonnet 5.5",
    ),
    "top_p": (
        6,
        "anthropic SDK 2.x messages.create has no top_p argument; non-default values are also "
        "rejected on Haiku 5.5 and Sonnet 5.5",
    ),
    "seed": (10, "no equivalent; record that determinism changes"),
    "frequency_penalty": (10, "no equivalent; record the change"),
    "presence_penalty": (10, "no equivalent; record the change"),
    "extra_headers": (23, "OpenRouter-only"),
    "extra_body": (23, "OpenRouter-only"),
}
RENAME_PARAMS = {
    "max_completion_tokens": ("max_tokens", 5),
    "stop": ("stop_sequences", 7),
}
KEEP_PARAMS = {"model", "messages", "max_tokens", "timeout"}
SYSTEM_ROLES = {"system", "developer"}
STOP_PARAMS = {
    "logprobs": 9,
    "top_logprobs": 9,
    "logit_bias": 9,
}
ASSIST_PARAMS = {
    "response_format": (11, "choose prompt-plus-validation or output_config.format (row 11/12)"),
    "tools": (13, "tool schemas change shape"),
    "tool_choice": (15, "forced tool_choice fails on Sonnet 5.5"),
    "parallel_tool_calls": (17, "becomes tool_choice.disable_parallel_tool_use"),
    "reasoning_effort": (19, "maps to thinking or output_config.effort per model"),
    "user": (31, "maps to metadata={'user_id': ...}"),
}
CLIENT_KEEP = {"max_retries", "timeout"}
CLIENT_DROP = {"api_key", "base_url", "default_headers", "organization", "project"}
TEXT_JOIN = '"".join(b.text for b in {var}.content if b.type == "text")'
FIELD_RENAMES = {
    "usage.prompt_tokens": ("usage.input_tokens", 28),
    "usage.completion_tokens": ("usage.output_tokens", 28),
}


@dataclass
class Edit:
    start: int  # byte offsets into the UTF-8 source
    end: int
    text: str


@dataclass
class Action:
    kind: str  # auto | assist | stop
    target: str
    change: str
    row: int | None
    line: int
    edits: list[Edit] = field(default_factory=list, repr=False)
    client_target: str | None = field(default=None, repr=False)

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "target": self.target,
            "change": self.change,
            "row": self.row,
            "line": self.line,
        }


@dataclass
class SitePlan:
    file: str
    line: int
    api: str
    function: str | None
    model: str | None
    target_model: str | None
    actions: list[Action] = field(default_factory=list)
    tests: list[str] = field(default_factory=list)

    @property
    def status(self) -> str:
        kinds = {a.kind for a in self.actions}
        return "blocked" if "stop" in kinds else "needs_assist" if "assist" in kinds else "auto"

    @property
    def risk(self) -> str:
        return {"blocked": "high", "needs_assist": "medium", "auto": "low"}[self.status]

    def to_dict(self) -> dict:
        return {
            "file": self.file,
            "line": self.line,
            "api": self.api,
            "function": self.function,
            "model": self.model,
            "target_model": self.target_model,
            "status": self.status,
            "risk": self.risk,
            "tests": self.tests,
            "actions": [a.to_dict() for a in self.actions],
        }


@dataclass
class FilePlan:
    file: str
    sites: list[SitePlan] = field(default_factory=list)
    clients: list[Action] = field(default_factory=list)
    imports: list[Action] = field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return any(s.status == "blocked" for s in self.sites) or any(
            a.kind == "stop" for a in self.clients
        )

    @property
    def appliable(self) -> bool:
        """Auto edits are applied only when nothing blocks and every client converts."""
        return not self.blocked and all(a.kind == "auto" for a in self.clients)

    def all_actions(self) -> list[Action]:
        return [a for s in self.sites for a in s.actions] + self.clients + self.imports

    def to_dict(self) -> dict:
        return {
            "file": self.file,
            "blocked": self.blocked,
            "sites": [s.to_dict() for s in self.sites],
            "clients": [a.to_dict() for a in self.clients],
            "imports": [a.to_dict() for a in self.imports],
        }


# ---- model IDs ---------------------------------------------------------------


def native_model_id(model: str | None, target_model: str | None) -> str | None:
    """Map an OpenRouter Anthropic slug to the native ID; other models go to target_model."""
    if model is None:
        return None
    m = re.fullmatch(r"anthropic/(claude-[a-z]+)-(\d+)(?:\.(\d+))?", model)
    if m:
        return "-".join(x for x in m.groups() if x)
    if model.startswith("claude-"):
        return model
    return target_model


# ---- byte offsets ------------------------------------------------------------


class _Src:
    def __init__(self, source: str):
        self.data = source.encode("utf-8")
        self.line_starts = [0]
        for i, b in enumerate(self.data):
            if b == 0x0A:
                self.line_starts.append(i + 1)

    def start(self, node: ast.AST) -> int:
        return self.line_starts[node.lineno - 1] + node.col_offset

    def end(self, node: ast.AST) -> int:
        return self.line_starts[node.end_lineno - 1] + node.end_col_offset

    def text(self, node: ast.AST) -> str:
        return self.data[self.start(node) : self.end(node)].decode("utf-8")

    def indent_of(self, node: ast.AST) -> str:
        line = self.data[self.line_starts[node.lineno - 1] : self.start(node)].decode("utf-8")
        return line if line.strip() == "" else ""


def _delete_item(src: _Src, items: list[ast.AST], idx: int) -> Edit:
    """Delete items[idx] from a comma-separated sequence, with its separator."""
    if idx < len(items) - 1:
        return Edit(src.start(items[idx]), src.start(items[idx + 1]), "")
    if idx > 0:
        return Edit(src.end(items[idx - 1]), src.end(items[idx]), "")
    return Edit(src.start(items[idx]), src.end(items[idx]), "")


def _insert_keyword(src: _Src, call: ast.Call, text: str) -> Edit:
    """Insert `text` as a keyword argument before messages= (else before the first argument)."""
    items = sorted([*call.args, *call.keywords], key=src.start)
    if not items:
        pos = src.end(call) - 1  # before ")"
        return Edit(pos, pos, text)
    msgs = [k for k in call.keywords if k.arg == "messages"]
    first = msgs[0] if msgs else items[0]
    pos = src.start(first)
    indent = src.indent_of(first)
    if indent and first.lineno > call.lineno:
        return Edit(pos, pos, f"{text},\n{indent}")
    return Edit(pos, pos, f"{text}, ")


# ---- planning ----------------------------------------------------------------


def _dict_literal(node: ast.AST) -> dict[str, ast.AST] | None:
    if not isinstance(node, ast.Dict) or any(k is None for k in node.keys):
        return None
    out = {}
    for k, v in zip(node.keys, node.values, strict=True):
        if not (isinstance(k, ast.Constant) and isinstance(k.value, str)):
            return None
        out[k.value] = v
    return out


def _role(d: dict[str, ast.AST] | None) -> str | None:
    if d is None:
        return None
    r = d.get("role")
    return r.value if isinstance(r, ast.Constant) and isinstance(r.value, str) else None


class _FilePlanner:
    def __init__(self, source: str, file: str, target_model: str | None):
        self.source = source
        self.file = file
        self.target_model = target_model
        self.tree = ast.parse(source, filename=file)
        self.src = _Src(source)
        self.ms = _ModuleScanner(self.tree, file)
        self.ms.run()
        self.const_nodes: dict[str, ast.Constant] = {}
        for stmt in self.tree.body:
            if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
                t = stmt.targets[0]
                if isinstance(t, ast.Name) and isinstance(stmt.value, ast.Constant):
                    self.const_nodes[t.id] = stmt.value
        self.const_edits: set[str] = set()

    def plan(self) -> FilePlan:
        fp = FilePlan(self.file)
        uses_anthropic = False
        for node, site in self.ms.call_nodes:
            sp = self._plan_call(node, site)
            fp.sites.append(sp)
        for node, client in self.ms.client_nodes:
            act = self._plan_client(node, client)
            fp.clients.append(act)
            uses_anthropic |= act.kind == "auto"
        if uses_anthropic:
            fp.imports += self._plan_imports()
        for c in fp.clients:
            if c.kind != "auto":
                for sp in fp.sites:
                    sp.actions.append(
                        Action(
                            "assist",
                            "client",
                            f"client at line {c.line} is not converted by the rules",
                            1,
                            sp.line,
                        )
                    )
        return fp

    # -- calls --
    def _plan_call(self, node: ast.Call, site: CallSite) -> SitePlan:
        target = native_model_id(site.model, self.target_model)
        sp = SitePlan(site.file, site.line, site.api, site.function, site.model, target)
        acts = sp.actions
        line = site.line
        if site.api == "openai.responses.create":
            acts.append(
                Action(
                    "stop",
                    "call",
                    "OpenAI Responses API (client.responses.create): detected, not supported by "
                    "this kit; port by hand",
                    None,
                    line,
                )
            )
            return sp
        if not site.api.startswith("openai.chat.completions"):
            acts.append(
                Action("assist", "call", "LiteLLM call: keep LiteLLM or port by hand", 24, line)
            )
            return sp
        if site.confidence != "high":
            acts.append(
                Action("assist", "call", "receiver not proven to be an OpenAI client", None, line)
            )
        if site.api.endswith(".parse"):
            acts.append(
                Action(
                    "assist",
                    "call",
                    "chat.completions.parse: use messages.parse with output_format",
                    12,
                    line,
                )
            )
        else:
            acts.append(self._rename_method(node, line))
        if node.args:
            acts.append(Action("assist", "args", "positional arguments", None, line))
        items = sorted([*node.args, *node.keywords], key=self.src.start)
        kws = {k.arg: k for k in node.keywords if k.arg}
        if any(k.arg is None for k in node.keywords):
            acts.append(
                Action(
                    "assist",
                    "**kwargs",
                    "parameters passed through **kwargs are not visible to the rules",
                    None,
                    line,
                )
            )
        for name, kw in kws.items():
            idx = items.index(kw)
            if name in KEEP_PARAMS:
                continue
            if name == "metadata":
                d = _dict_literal(kw.value)
                if d is not None and set(d) == {"user_id"}:
                    continue
                acts.append(
                    Action(
                        "assist",
                        "metadata",
                        "Claude metadata accepts only user_id; other keys are rejected",
                        31,
                        line,
                    )
                )
                continue
            if name in DROP_PARAMS:
                row, why = DROP_PARAMS[name]
                acts.append(
                    Action(
                        "auto",
                        name,
                        f"drop {name} ({why})",
                        row,
                        line,
                        [_delete_item(self.src, items, idx)],
                    )
                )
            elif name in RENAME_PARAMS:
                new, row = RENAME_PARAMS[name]
                if new in kws:
                    acts.append(Action("assist", name, f"both {name} and {new} given", row, line))
                    continue
                e = Edit(self.src.start(kw), self.src.start(kw) + len(name.encode()), new)
                acts.append(Action("auto", name, f"rename {name} to {new}", row, line, [e]))
            elif name in STOP_PARAMS:
                acts.append(
                    Action("stop", name, f"{name} has no equivalent", STOP_PARAMS[name], line)
                )
            elif name == "n":
                if isinstance(kw.value, ast.Constant) and kw.value.value == 1:
                    acts.append(
                        Action(
                            "auto", "n", "drop n=1", 8, line, [_delete_item(self.src, items, idx)]
                        )
                    )
                else:
                    acts.append(Action("stop", "n", "n > 1 has no equivalent", 8, line))
            elif name == "stream":
                if isinstance(kw.value, ast.Constant) and kw.value.value is False:
                    continue
                acts.append(
                    Action(
                        "assist",
                        "stream",
                        "streaming: use messages.stream and rewrite the chunk loop",
                        21,
                        line,
                    )
                )
            elif name in ASSIST_PARAMS:
                row, why = ASSIST_PARAMS[name]
                acts.append(Action("assist", name, why, row, line))
            else:
                acts.append(Action("assist", name, f"unknown parameter {name}", None, line))
        has_star = any(k.arg is None for k in node.keywords)
        if "max_tokens" not in kws and "max_completion_tokens" not in kws and not has_star:
            e = _insert_keyword(self.src, node, f"max_tokens={DEFAULT_MAX_TOKENS}")
            acts.append(
                Action(
                    "auto",
                    "max_tokens",
                    f"add max_tokens={DEFAULT_MAX_TOKENS} "
                    "(required; thinking counts toward it on 5.5 models)",
                    5,
                    line,
                    [e],
                )
            )
        acts.extend(self._plan_model(kws.get("model"), site, target, line))
        acts.extend(self._plan_messages(node, kws.get("messages"), line))
        acts.extend(self._plan_fields(node, site, line))
        return sp

    def _rename_method(self, node: ast.Call, line: int) -> Action:
        func = node.func
        if not isinstance(func, ast.Attribute):
            return Action(
                "assist",
                "call",
                "create method bound to a local name; rename where it is bound",
                1,
                line,
            )
        comp = func.value
        if isinstance(comp, ast.Attribute) and comp.attr in (
            "with_raw_response",
            "with_streaming_response",
        ):
            return Action(
                "assist",
                "call",
                f"chain through .{comp.attr}: the raw response wraps a different body",
                None,
                line,
            )
        if not (
            isinstance(comp, ast.Attribute)
            and comp.attr == "completions"
            and isinstance(comp.value, ast.Attribute)
            and comp.value.attr == "chat"
        ):
            return Action(
                "assist",
                "call",
                "chat or completions namespace bound to a local name; rename where it is bound",
                1,
                line,
            )
        chat = comp.value  # X.chat
        recv = chat.value
        if isinstance(recv, ast.Attribute) and recv.attr in (
            "beta",
            "with_raw_response",
            "with_streaming_response",
        ):
            return Action("assist", "call", f"chain through .{recv.attr}", None, line)
        if isinstance(recv, ast.Name) and self.ms.module_aliases.get(recv.id) == "openai":
            return Action(
                "assist",
                "call",
                "module-level default client (openai.chat...); "
                "create an anthropic.Anthropic() client",
                1,
                line,
            )
        start, end = self.src.end(recv), self.src.end(func)
        start += self.src.data[start:end].find(b"chat")
        e = Edit(start, end, "messages.create")
        return Action("auto", "call", "chat.completions.create to messages.create", 1, line, [e])

    def _plan_model(self, kw: ast.keyword | None, site: CallSite, target: str | None, line: int):
        if kw is None:
            return [Action("assist", "model", "no model argument", 3, line)]
        if target is None:
            why = "model is dynamic" if site.model is None else f"no target for {site.model}"
            return [Action("assist", "model", f"{why}; choose the Claude model", 3, line)]
        if site.model == target:
            return []
        v = kw.value
        if isinstance(v, ast.Constant):
            e = Edit(self.src.start(v), self.src.end(v), json.dumps(target))
            return [Action("auto", "model", f"model {site.model!r} to {target!r}", 3, line, [e])]
        if isinstance(v, ast.Name) and v.id in self.const_nodes:
            if v.id in self.const_edits:
                return []
            self.const_edits.add(v.id)
            c = self.const_nodes[v.id]
            e = Edit(self.src.start(c), self.src.end(c), json.dumps(target))
            return [
                Action(
                    "auto",
                    "model",
                    f"constant {v.id} {site.model!r} to {target!r}",
                    3,
                    c.lineno,
                    [e],
                )
            ]
        return [Action("assist", "model", "model expression cannot be rewritten safely", 3, line)]

    def _plan_messages(self, node: ast.Call, kw: ast.keyword | None, line: int):
        if kw is None:
            return [Action("assist", "messages", "no messages argument", 4, line)]
        v = kw.value
        if not isinstance(v, ast.List):
            return [
                Action(
                    "assist",
                    "messages",
                    "messages built elsewhere; check for system and tool roles at runtime",
                    4,
                    line,
                )
            ]
        dicts = [_dict_literal(e) for e in v.elts]
        roles = [_role(d) for d in dicts]
        acts = []
        if "tool" in roles:
            acts.append(Action("assist", "messages", "tool result messages change shape", 20, line))
        if None in roles:
            acts.append(Action("assist", "messages", "message entries not literal dicts", 4, line))
        sys_idx = [i for i, r in enumerate(roles) if r in SYSTEM_ROLES]
        if not sys_idx:
            return acts
        lead = sys_idx == list(range(len(sys_idx)))
        if not lead:
            acts.append(
                Action(
                    "assist",
                    "messages",
                    "system or developer message after a user or assistant turn",
                    4,
                    line,
                )
            )
            return acts
        if any(set(dicts[i]) != {"role", "content"} for i in sys_idx):
            acts.append(Action("assist", "messages", "system message has extra keys", 4, line))
            return acts
        contents = [dicts[i]["content"] for i in sys_idx]
        if len(contents) == 1:
            system = self.src.text(contents[0])
        elif all(isinstance(c, ast.Constant) and isinstance(c.value, str) for c in contents):
            system = json.dumps("\n\n".join(c.value for c in contents))
        else:
            system = '"\\n\\n".join([' + ", ".join(self.src.text(c) for c in contents) + "])"
        edits = [Edit(self.src.start(v.elts[0]), self.src.start(v.elts[len(sys_idx)]), "")]
        if len(sys_idx) == len(v.elts):
            edits = [Edit(self.src.start(v.elts[0]), self.src.end(v.elts[-1]), "")]
        edits.append(_insert_keyword(self.src, node, f"system={system}"))
        used = sorted({roles[i] for i in sys_idx})
        what = "the system message" if len(sys_idx) == 1 else f"{len(sys_idx)} leading messages"
        acts.append(
            Action(
                "auto",
                "messages",
                f"move {what} ({'/'.join(used)}) to system=, joined with blank lines",
                4,
                line,
                edits,
            )
        )
        return acts

    def _plan_fields(self, node: ast.Call, site: CallSite, line: int):
        acts = []
        if site.response_escapes:
            acts.append(
                Action(
                    "assist",
                    "response",
                    "the response object leaves this function; callers may read OpenAI fields",
                    25,
                    line,
                )
            )
        parent = self.ms.parents.get(node)
        if isinstance(parent, ast.Await):
            parent = self.ms.parents.get(parent)
        var = None
        if isinstance(parent, ast.Assign) and len(parent.targets) == 1:
            if isinstance(parent.targets[0], ast.Name):
                var = parent.targets[0].id
        scope = self.ms.enclosing_function(node) or self.tree
        handled: set[str] = set()
        if var:
            for n in ast.walk(scope):
                if not isinstance(n, ast.Attribute) or n.lineno < node.lineno:
                    continue
                text = ast.unparse(n)
                if text == f"{var}.choices[0].message.content":
                    e = Edit(self.src.start(n), self.src.end(n), TEXT_JOIN.format(var=var))
                    acts.append(
                        Action(
                            "auto",
                            "choices[0].message.content",
                            "join the text blocks of response.content",
                            25,
                            n.lineno,
                            [e],
                        )
                    )
                    handled.add("choices[0].message.content")
                for old, (new, row) in FIELD_RENAMES.items():
                    if text == f"{var}.{old}":
                        e = Edit(self.src.start(n), self.src.end(n), f"{var}.{new}")
                        acts.append(Action("auto", old, f"{old} to {new}", row, n.lineno, [e]))
                        handled.add(old)
        for f in site.fields:
            if f in handled:
                continue
            row = (
                27
                if "finish_reason" in f
                else 26
                if "tool_calls" in f
                else 28
                if (f.startswith("usage"))
                else 25
            )
            acts.append(Action("assist", f, f"response field {f} has no direct rename", row, line))
        return acts

    # -- clients --
    def _plan_client(self, node: ast.Call, client: ClientSite) -> Action:
        line = client.line
        if client.provider not in ("openai", "openrouter") or client.cls not in (
            "OpenAI",
            "AsyncOpenAI",
        ):
            return Action(
                "assist", "client", f"{client.cls} with provider {client.provider}", 1, line
            )
        if node.args:
            return Action("assist", "client", "positional client arguments", 1, line)
        other = self._other_client_uses(node, client)
        if other:
            return Action(
                "assist",
                "client",
                f"client also used outside chat completions (line {other})",
                1,
                line,
            )
        kept, dropped = [], []
        for k in node.keywords:
            if k.arg in CLIENT_KEEP:
                kept.append(self.src.text(k))
            elif k.arg in CLIENT_DROP:
                dropped.append(k.arg)
            else:
                return Action("assist", "client", f"client argument {k.arg}", 1, line)
        cls = "AsyncAnthropic" if client.cls == "AsyncOpenAI" else "Anthropic"
        e = Edit(self.src.start(node), self.src.end(node), f"anthropic.{cls}({', '.join(kept)})")
        note = f"{client.cls}(...) to anthropic.{cls}()"
        if dropped:
            note += f"; drops {', '.join(dropped)} (key now from ANTHROPIC_API_KEY)"
        act = Action("auto", "client", note, 1, line, [e])
        act.client_target = client.target
        return act

    def _other_client_uses(self, node: ast.Call, client: ClientSite) -> int | None:
        """Line of the first use of this client that is not a chat completions call, if any."""

        def chat_use(n: ast.AST) -> bool:
            p = self.ms.parents.get(n)
            while isinstance(p, ast.Attribute) and p.attr in ("with_raw_response", "beta"):
                p = self.ms.parents.get(p)
            while (
                isinstance(p, ast.Attribute)
                and p.attr in ("with_options", "copy")
                and isinstance(self.ms.parents.get(p), ast.Call)
            ):
                p = self.ms.parents.get(self.ms.parents.get(p))
            return isinstance(p, ast.Attribute) and p.attr == "chat"

        if client.target is None:
            return None if chat_use(node) else node.lineno
        for n in ast.walk(self.tree):
            if isinstance(n, (ast.Name, ast.Attribute)) and isinstance(
                getattr(n, "ctx", None), ast.Load
            ):
                if self.ms._target_name(n) == client.target and not chat_use(n):
                    return n.lineno
        return None

    def _plan_imports(self) -> list[Action]:
        for n in ast.walk(self.tree):
            if isinstance(n, ast.Import) and any(a.name == "anthropic" for a in n.names):
                return []
        acts = []
        for n in ast.walk(self.tree):
            is_openai = (
                isinstance(n, ast.Import) and any(a.name.split(".")[0] == "openai" for a in n.names)
            ) or (isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[0] == "openai")
            if is_openai:
                pos = self.src.end(n)
                indent = " " * n.col_offset
                acts.append(
                    Action(
                        "auto",
                        "import",
                        "add import anthropic",
                        1,
                        n.lineno,
                        [Edit(pos, pos, f"\n{indent}import anthropic")],
                    )
                )
        if not acts:
            acts.append(Action("assist", "import", "add import anthropic", 1, 1))
        return acts


def plan_source(source: str, file: str = "<string>", target_model: str | None = None) -> FilePlan:
    return _FilePlanner(source, file, target_model).plan()


def apply_edits(source: str, edits: list[Edit]) -> str:
    data = source.encode("utf-8")
    ordered = sorted(edits, key=lambda e: (e.start, e.end))
    for a, b in zip(ordered, ordered[1:], strict=False):
        if b.start < a.end:
            raise ValueError(f"overlapping edits at bytes {a.start}-{a.end} and {b.start}")
    for e in reversed(ordered):
        data = data[: e.start] + e.text.encode("utf-8") + data[e.end :]
    return data.decode("utf-8")


def apply_source(source: str, plan: FilePlan, allow_partial: bool = False) -> str:
    """Apply every auto edit in the file, or none.

    Edits are applied only when plan.appliable (no stop item, every client converts). Unless
    allow_partial is set, every call site must also be fully mechanical: a file with an open
    assist item is left unchanged, because a half-converted call fails at runtime.
    """
    if not plan.appliable:
        return source
    if not allow_partial and any(s.status != "auto" for s in plan.sites):
        return source
    edits = [e for a in plan.all_actions() if a.kind == "auto" for e in a.edits]
    out = apply_edits(source, edits)
    ast.parse(out)  # the rules must never produce invalid Python
    return out


def test_references(tree: ast.Module, test_rel: str, src_rel: str, function: str) -> bool:
    """True if a test module imports the source module and refers to the function in code.

    Accepted: `from mod import fn` (or the function's class), or importing the module (or
    `from pkg import mod`) and then an attribute reference `mod.fn` / `mod.Class` in code. Names in
    strings and comments do not count, because the ast has no comments and strings are not names.
    """
    mods = module_names(src_rel)
    parts = function.split(".")
    wanted = {parts[0], parts[-1]}  # the function, or for a method its class and name
    imported_names: set[str] = set()
    mod_aliases: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom):
            m = _resolve_from(test_rel, n)
            for al in n.names:
                if m in mods and al.name in wanted:
                    imported_names.add(al.asname or al.name)
                if m and f"{m}.{al.name}" in mods:
                    mod_aliases.add(al.asname or al.name)
        elif isinstance(n, ast.Import):
            for al in n.names:
                if al.name in mods:
                    mod_aliases.add(al.asname or al.name)
    if imported_names:
        return True
    for n in ast.walk(tree):
        if (
            isinstance(n, ast.Attribute)
            and n.attr in wanted
            and ast.unparse(n.value) in mod_aliases
        ):
            return True
    return False


def find_tests(
    root: Path, function: str | None, src_rel: str | None = None, trees: dict | None = None
) -> list[str]:
    """Test files that import the call site's module and use its function (resolved with ast)."""
    if not function or src_rel is None:
        return []
    hits = []
    for p in iter_python_files(root):
        rel = str(p.relative_to(root))
        name = Path(rel).name
        if not (name.startswith("test_") or name.endswith("_test.py")):
            continue
        tree = (trees or {}).get(rel)
        if tree is None:
            try:
                tree = ast.parse(p.read_text(encoding="utf-8"), filename=rel)
            except (SyntaxError, UnicodeDecodeError):
                continue
        if test_references(tree, rel, src_rel, function):
            hits.append(rel)
    return hits


def module_names(rel: str) -> set[str]:
    """Dotted module names a file can be imported as (with and without a leading src/)."""
    parts = list(Path(rel).with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    names = {".".join(parts)} if parts else set()
    if len(parts) > 1 and parts[0] == "src":
        names.add(".".join(parts[1:]))
    return names


def _resolve_from(rel: str, node: ast.ImportFrom) -> str | None:
    """Absolute module of a (possibly relative) `from ... import` in file rel."""
    if node.level == 0:
        return node.module
    pkg = list(Path(rel).parent.parts)
    if node.level > 1:
        pkg = pkg[: len(pkg) - (node.level - 1)]
    base = ".".join(pkg)
    if node.module:
        return f"{base}.{node.module}" if base else node.module
    return base


def importers_of(trees: dict[str, ast.Module], rel: str, name: str) -> list[str]:
    """Files (other than rel) that import `name` from rel's module, or use mod.name."""
    mods = module_names(rel)
    hits = []
    for other, tree in trees.items():
        if other == rel:
            continue
        aliases: set[str] = set()
        found = False
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom):
                m = _resolve_from(other, n)
                if m in mods and any(a.name in (name, "*") for a in n.names):
                    found = True
                for a in n.names:  # from pkg import llm
                    if m and f"{m}.{a.name}" in mods:
                        aliases.add(a.asname or a.name)
            elif isinstance(n, ast.Import):
                for a in n.names:
                    if a.name in mods:
                        aliases.add(a.asname or a.name)
        if not found and aliases:
            for n in ast.walk(tree):
                if isinstance(n, ast.Attribute) and n.attr == name:
                    base = ast.unparse(n.value)
                    if base in aliases:
                        found = True
                        break
        if found:
            hits.append(other)
    return sorted(hits)


def _mark_shared_clients(plans: list[FilePlan], trees: dict[str, ast.Module]) -> None:
    """A module-level client that other files import is converted only with all its users.

    The rules convert one file at a time, so converting a shared client would leave the
    importing files calling OpenAI methods on an Anthropic client. Such clients become assist.
    """
    for fp in plans:
        for i, act in enumerate(fp.clients):
            target = getattr(act, "client_target", None)
            if act.kind != "auto" or not target or "." in target:
                continue
            users = importers_of(trees, fp.file, target)
            if not users:
                continue
            fp.clients[i] = Action(
                "assist",
                "client",
                f"client `{target}` is imported by {', '.join(users)}; convert it together with "
                "the call sites in those files",
                1,
                act.line,
            )
            for sp in fp.sites:
                sp.actions.append(
                    Action(
                        "assist",
                        "client",
                        f"client at line {act.line} is shared with other "
                        "files and not converted by the rules",
                        1,
                        sp.line,
                    )
                )
        if not any(a.kind == "auto" for a in fp.clients):
            fp.imports = [a for a in fp.imports if a.target != "import"]


def plan_path(
    root: str | Path, target_model: str | None = None, require_tests: bool = True
) -> list[FilePlan]:
    root = Path(root)
    plans = []
    trees: dict[str, ast.Module] = {}
    for p in iter_python_files(root):
        rel = str(p.relative_to(root)) if root.is_dir() else p.name
        try:
            trees[rel] = ast.parse(p.read_text(encoding="utf-8"), filename=rel)
        except (SyntaxError, UnicodeDecodeError):
            continue
    for p in iter_python_files(root):
        rel = str(p.relative_to(root)) if root.is_dir() else p.name
        if rel.startswith("tests/") or Path(rel).name.startswith("test_"):
            continue
        try:
            fp = plan_source(p.read_text(encoding="utf-8"), rel, target_model)
        except (SyntaxError, UnicodeDecodeError):
            continue
        if not fp.sites and not fp.clients:
            continue
        for sp in fp.sites:
            sp.tests = find_tests(root, sp.function, rel, trees) if root.is_dir() else []
            if require_tests and not sp.tests:
                sp.actions.append(
                    Action(
                        "stop",
                        "tests",
                        "no test imports this module and uses this function; add one before "
                        "changing the call",
                        None,
                        sp.line,
                    )
                )
        plans.append(fp)
    _mark_shared_clients(plans, trees)
    return plans
