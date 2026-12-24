"""Find OpenAI-style model calls in Python source with the ast module.

Detects:
- client construction: OpenAI, AsyncOpenAI, AzureOpenAI, AsyncAzureOpenAI (any import alias),
  with the provider inferred from base_url (OpenRouter, a custom URL, or dynamic), and the
  LiteLLM Router;
- calls: <client>.chat.completions.create / .parse (also via with_options(), beta, module-level
  openai.chat...), litellm.completion / acompletion (any alias), Router.completion / acompletion,
  and a create method bound to a local name;
- per call: file, line, parameters, model (literal or module constant, else dynamic), stream flag,
  async, the enclosing function, and the response fields the code reads;
- wrapper functions: functions whose model or client comes from the caller.

Static analysis only; nothing is imported or executed.
"""

from __future__ import annotations

import ast
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

CLIENT_CLASSES = {
    "openai.OpenAI": "OpenAI",
    "openai.AsyncOpenAI": "AsyncOpenAI",
    "openai.AzureOpenAI": "AzureOpenAI",
    "openai.AsyncAzureOpenAI": "AsyncAzureOpenAI",
    "litellm.Router": "Router",
}
LITELLM_FUNCS = {
    "litellm.completion": "litellm.completion",
    "litellm.acompletion": "litellm.acompletion",
}
CHAT_METHODS = {"create", "parse"}
PASSTHROUGH_ATTRS = {"with_raw_response", "with_streaming_response", "beta"}
PASSTHROUGH_CALLS = {"with_options", "copy"}
SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "__pycache__",
    "site-packages",
    "build",
    "dist",
    ".tox",
}


@dataclass
class ClientSite:
    file: str
    line: int
    cls: str
    provider: str  # openai | openrouter | azure | litellm | custom | dynamic
    base_url: str | None
    target: str | None


@dataclass
class CallSite:
    file: str
    line: int
    api: str
    model: str | None
    model_expr: str | None
    stream: bool | None
    is_async: bool
    params: dict[str, str]
    fields: list[str]
    function: str | None
    receiver: str
    confidence: str  # high | low
    response_escapes: bool = False


@dataclass
class Wrapper:
    file: str
    name: str
    line: int
    reason: str
    callers: list[dict] = field(default_factory=list)


@dataclass
class ScanResult:
    root: str
    files_scanned: int = 0
    clients: list[ClientSite] = field(default_factory=list)
    call_sites: list[CallSite] = field(default_factory=list)
    wrappers: list[Wrapper] = field(default_factory=list)
    errors: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _is_self_attr(n: ast.AST) -> bool:
    return isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "self"


def _unparse(node: ast.AST, limit: int = 120) -> str:
    text = ast.unparse(node)
    return text if len(text) <= limit else text[: limit - 3] + "..."


class _ModuleScanner:
    def __init__(self, tree: ast.Module, file: str):
        self.tree = tree
        self.file = file
        self.parents: dict[ast.AST, ast.AST] = {}
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                self.parents[child] = node
        self.module_aliases: dict[str, str] = {}
        self.name_aliases: dict[str, str] = {}
        self.consts: dict[str, str] = {}
        self.local_classes: set[str] = set()
        self.client_vars: dict[str, ClientSite] = {}
        self.router_vars: set[str] = set()
        self.non_client_vars: set[str] = set()
        self.method_aliases: dict[str, tuple[str, str, str]] = {}
        self.clients: list[ClientSite] = []
        self.calls: list[CallSite] = []
        self.call_nodes: list[tuple[ast.Call, CallSite]] = []
        self.ns_aliases: dict[str, dict[str, ast.AST]] = {"chat": {}, "completions": {}}
        self.client_nodes: list[tuple[ast.Call, ClientSite]] = []
        self.wrappers: list[Wrapper] = []

    # ---- name resolution -------------------------------------------------
    def _collect_imports(self) -> None:
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    root = a.name.split(".")[0]
                    if root in ("openai", "litellm"):
                        self.module_aliases[a.asname or root] = a.name if a.asname else root
            elif isinstance(node, ast.ImportFrom) and node.module:
                root = node.module.split(".")[0]
                if root in ("openai", "litellm"):
                    for a in node.names:
                        self.name_aliases[a.asname or a.name] = f"{root}.{a.name}"
            elif isinstance(node, ast.ClassDef):
                self.local_classes.add(node.name)
        for stmt in self.tree.body:
            if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
                t = stmt.targets[0]
                if isinstance(t, ast.Name) and isinstance(stmt.value, ast.Constant):
                    if isinstance(stmt.value.value, str):
                        self.consts[t.id] = stmt.value.value

    def resolve(self, node: ast.AST) -> str | None:
        if isinstance(node, ast.Name):
            if node.id in self.module_aliases:
                return self.module_aliases[node.id]
            if node.id in self.name_aliases:
                return self.name_aliases[node.id]
            return None
        if isinstance(node, ast.Attribute):
            base = self.resolve(node.value)
            return f"{base}.{node.attr}" if base else None
        return None

    def _const_str(self, node: ast.AST | None) -> str | None:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.Name) and node.id in self.consts:
            return self.consts[node.id]
        return None

    @staticmethod
    def _target_name(node: ast.AST) -> str | None:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            return f"{node.value.id}.{node.attr}"
        return None

    def _assign_target(self, node: ast.AST) -> str | None:
        parent = self.parents.get(node)
        if isinstance(parent, ast.Assign) and len(parent.targets) == 1:
            return self._target_name(parent.targets[0])
        if isinstance(parent, ast.AnnAssign):
            return self._target_name(parent.target)
        return None

    def enclosing_function(self, node: ast.AST) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
        cur = self.parents.get(node)
        while cur is not None:
            if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef)):
                return cur
            cur = self.parents.get(cur)
        return None

    def qualname(self, node: ast.AST) -> str | None:
        names = []
        cur = self.parents.get(node)
        while cur is not None:
            if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.append(cur.name)
            cur = self.parents.get(cur)
        return ".".join(reversed(names)) or None

    # ---- clients ---------------------------------------------------------
    def _collect_clients(self) -> None:
        for node in ast.walk(self.tree):
            if not isinstance(node, ast.Call):
                continue
            dotted = self.resolve(node.func)
            if dotted in CLIENT_CLASSES:
                cls = CLIENT_CLASSES[dotted]
                kwargs = {k.arg: k.value for k in node.keywords if k.arg}
                base_url = None
                if cls == "Router":
                    provider = "litellm"
                elif "Azure" in cls:
                    provider = "azure"
                elif "base_url" not in kwargs:
                    provider = "openai"
                else:
                    base_url = self._const_str(kwargs["base_url"])
                    if base_url is None:
                        provider = "dynamic"
                        base_url = "<dynamic: " + _unparse(kwargs["base_url"]) + ">"
                    elif "openrouter.ai" in base_url:
                        provider = "openrouter"
                    elif "api.openai.com" in base_url:
                        provider = "openai"
                    else:
                        provider = "custom"
                target = self._assign_target(node)
                line = getattr(node.func, "end_lineno", node.lineno) or node.lineno
                site = ClientSite(self.file, line, cls, provider, base_url, target)
                self.clients.append(site)
                self.client_nodes.append((node, site))
                if target:
                    if cls == "Router":
                        self.router_vars.add(target)
                    else:
                        self.client_vars[target] = site
            elif isinstance(node.func, ast.Name) and node.func.id in self.local_classes:
                # An instance of a class defined in this file is not an OpenAI client.
                target = self._assign_target(node)
                if target:
                    self.non_client_vars.add(target)
        self.non_client_vars -= set(self.client_vars) | self.router_vars

    # ---- receivers -------------------------------------------------------
    def _chat_receiver(self, func: ast.AST) -> tuple[ast.AST, str] | None:
        """For func = X.chat.completions.<create|parse>, return (X, method).

        Also accepts .with_raw_response / .with_streaming_response before the method, and the
        chat or completions namespace bound to a local name
        (chat = X.chat; comp = X.chat.completions).
        """
        if not (isinstance(func, ast.Attribute) and func.attr in CHAT_METHODS):
            return None
        comp = func.value
        while isinstance(comp, ast.Attribute) and comp.attr in (
            "with_raw_response",
            "with_streaming_response",
        ):
            comp = comp.value
        if isinstance(comp, ast.Name) and comp.id in self.ns_aliases.get("completions", {}):
            return self.ns_aliases["completions"][comp.id], func.attr
        if not (isinstance(comp, ast.Attribute) and comp.attr == "completions"):
            return None
        chat = comp.value
        if isinstance(chat, ast.Name) and chat.id in self.ns_aliases.get("chat", {}):
            return self.ns_aliases["chat"][chat.id], func.attr
        if not (isinstance(chat, ast.Attribute) and chat.attr == "chat"):
            return None
        recv = chat.value
        while True:
            if isinstance(recv, ast.Attribute) and recv.attr in PASSTHROUGH_ATTRS:
                recv = recv.value
            elif (
                isinstance(recv, ast.Call)
                and isinstance(recv.func, ast.Attribute)
                and recv.func.attr in PASSTHROUGH_CALLS
            ):
                recv = recv.func.value
            else:
                break
        return recv, func.attr

    def _classify_receiver(self, recv: ast.AST, at: ast.AST) -> str | None:
        """Return 'high', 'low', or None (not an OpenAI client)."""
        if isinstance(recv, ast.Call):
            return "high" if self.resolve(recv.func) in CLIENT_CLASSES else None
        if isinstance(recv, ast.Name) and self.module_aliases.get(recv.id) == "openai":
            return "high"  # module-level default client
        name = self._target_name(recv)
        if name is None:
            return "low"
        if name in self.client_vars:
            return "high"
        if name in self.non_client_vars:
            return None
        return "low"

    # ---- calls -----------------------------------------------------------
    def _collect_namespace_aliases(self) -> None:
        """chat = <client>.chat; comp = <client>.chat.completions or comp = chat.completions."""
        self.ns_aliases = {"chat": {}, "completions": {}}
        for node in ast.walk(self.tree):
            if not (isinstance(node, ast.Assign) and len(node.targets) == 1):
                continue
            t, v = node.targets[0], node.value
            if not (isinstance(t, ast.Name) and isinstance(v, ast.Attribute)):
                continue
            if v.attr == "chat":
                if self._classify_receiver(v.value, node):
                    self.ns_aliases["chat"][t.id] = v.value
            elif v.attr == "completions":
                inner = v.value
                if isinstance(inner, ast.Attribute) and inner.attr == "chat":
                    if self._classify_receiver(inner.value, node):
                        self.ns_aliases["completions"][t.id] = inner.value
                elif isinstance(inner, ast.Name) and inner.id in self.ns_aliases["chat"]:
                    self.ns_aliases["completions"][t.id] = self.ns_aliases["chat"][inner.id]

    def _collect_method_aliases(self) -> None:
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Assign) and len(node.targets) == 1:
                t = node.targets[0]
                if isinstance(t, ast.Name) and isinstance(node.value, ast.Attribute):
                    hit = self._chat_receiver(node.value)
                    if hit:
                        conf = self._classify_receiver(hit[0], node)
                        if conf:
                            api = f"openai.chat.completions.{hit[1]}"
                            self.method_aliases[t.id] = (api, conf, _unparse(hit[0]))

    def _collect_calls(self) -> None:
        for node in ast.walk(self.tree):
            if not isinstance(node, ast.Call):
                continue
            api = conf = receiver = None
            hit = self._chat_receiver(node.func)
            if hit:
                conf = self._classify_receiver(hit[0], node)
                if conf:
                    api = f"openai.chat.completions.{hit[1]}"
                    receiver = _unparse(hit[0])
            elif (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "create"
                and isinstance(node.func.value, ast.Attribute)
                and node.func.value.attr == "responses"
                and self._classify_receiver(node.func.value.value, node) == "high"
            ):
                api, conf = "openai.responses.create", "high"
                receiver = _unparse(node.func.value.value)
            else:
                dotted = self.resolve(node.func)
                if dotted in LITELLM_FUNCS:
                    api, conf, receiver = LITELLM_FUNCS[dotted], "high", "litellm"
                elif (
                    isinstance(node.func, ast.Attribute)
                    and node.func.attr in ("completion", "acompletion")
                    and self._target_name(node.func.value) in self.router_vars
                ):
                    api = f"litellm.Router.{node.func.attr}"
                    conf, receiver = "high", self._target_name(node.func.value)
                elif isinstance(node.func, ast.Name) and node.func.id in self.method_aliases:
                    api, conf, receiver = self.method_aliases[node.func.id]
            if api:
                site = self._make_call(node, api, conf, receiver)
                self.calls.append(site)
                self.call_nodes.append((node, site))

    def _make_call(self, node: ast.Call, api: str, conf: str, receiver: str) -> CallSite:
        params: dict[str, str] = {}
        has_star = False
        for k in node.keywords:
            if k.arg is None:
                has_star = True
                params["**"] = _unparse(k.value)
            elif isinstance(k.value, ast.Constant):
                params[k.arg] = repr(k.value.value)
            else:
                params[k.arg] = _unparse(k.value)
        kw = {k.arg: k.value for k in node.keywords if k.arg}
        model_node = kw.get("model")
        model = self._const_str(model_node)
        if "stream" in kw:
            s = kw["stream"]
            stream = s.value if isinstance(s, ast.Constant) and isinstance(s.value, bool) else None
        else:
            stream = None if has_star else False
        parent = self.parents.get(node)
        is_async = isinstance(parent, ast.Await) or api.endswith("acompletion")
        line = getattr(node.func, "end_lineno", None) or node.lineno
        fields, escapes = self._fields_read(node)
        return CallSite(
            file=self.file,
            line=line,
            api=api,
            model=model,
            model_expr=_unparse(model_node) if model_node is not None else None,
            stream=stream,
            is_async=is_async,
            params=params,
            fields=fields,
            function=self.qualname(node),
            receiver=receiver,
            confidence=conf,
            response_escapes=escapes,
        )

    # ---- response fields -------------------------------------------------
    def _chain_up(self, node: ast.AST) -> tuple[str, ast.AST]:
        """Climb attribute/subscript accesses rooted at node. Returns (path, top node)."""
        parts: list[str] = []
        cur = node
        while True:
            parent = self.parents.get(cur)
            if isinstance(parent, ast.Attribute) and parent.value is cur:
                grand = self.parents.get(parent)
                if isinstance(grand, ast.Call) and grand.func is parent:
                    break  # method call such as .strip(): stop before the method name
                parts.append("." + parent.attr)
                cur = parent
            elif isinstance(parent, ast.Subscript) and parent.value is cur:
                sl = parent.slice
                if isinstance(sl, ast.Constant) and isinstance(sl.value, int):
                    parts.append(f"[{sl.value}]")
                elif isinstance(sl, ast.Constant) and isinstance(sl.value, str):
                    parts.append("." + sl.value)
                else:
                    parts.append("[*]")
                cur = parent
            else:
                break
        return "".join(parts).lstrip("."), cur

    def _scope_nodes(self, at: ast.AST) -> list[ast.AST]:
        fn = self.enclosing_function(at)
        root = fn if fn is not None else self.tree
        return list(ast.walk(root))

    def _uses_of(self, var: str, after: ast.AST, prefix: str, depth: int, out: list, esc: list):
        if depth > 4:
            return
        start = after.lineno
        for n in self._scope_nodes(after):
            if not (isinstance(n, ast.Name) and n.id == var and isinstance(n.ctx, ast.Load)):
                continue
            if n.lineno < start:
                continue
            self._record_from(n, prefix, depth, out, esc)

    def _record_from(self, node: ast.AST, prefix: str, depth: int, out: list, esc: list):
        path, top = self._chain_up(node)
        full = ".".join(p for p in (prefix, path) if p)
        full = full.replace(".[", "[")
        parent = self.parents.get(top)
        # Iteration over a stream: fields are read from each chunk.
        if isinstance(parent, (ast.For, ast.AsyncFor)) and parent.iter is top:
            if isinstance(parent.target, ast.Name):
                self._uses_of(parent.target.id, parent, full, depth + 1, out, esc)
            return
        # Alias: x = resp.choices[0]  -> follow x.
        if isinstance(parent, ast.Assign) and len(parent.targets) == 1 and parent.value is top:
            t = parent.targets[0]
            if isinstance(t, ast.Name):
                before = len(out)
                self._uses_of(t.id, parent, full, depth + 1, out, esc)
                if len(out) == before and full:
                    out.append(full)
                return
        if full:
            out.append(full)
        else:
            esc.append(True)

    def _fields_read(self, call: ast.Call) -> tuple[list[str], bool]:
        node: ast.AST = call
        parent = self.parents.get(node)
        if isinstance(parent, ast.Await):
            node = parent
        out: list[str] = []
        esc: list[bool] = []
        self._record_from(node, "", 0, out, esc)
        seen: dict[str, None] = {}
        for f in out:
            seen.setdefault(f, None)
        return list(seen), bool(esc)

    # ---- wrappers --------------------------------------------------------
    def _collect_wrappers(self) -> None:
        by_fn: dict[ast.AST, list[str]] = {}
        for node, _site in self.call_nodes:
            fn = self.enclosing_function(node)
            if fn is None:
                continue
            params = {a.arg for a in fn.args.args + fn.args.kwonlyargs + fn.args.posonlyargs}
            params.discard("self")
            reasons = []
            model_node = next((k.value for k in node.keywords if k.arg == "model"), None)
            if model_node is not None:
                names = {n.id for n in ast.walk(model_node) if isinstance(n, ast.Name)}
                if names & params:
                    reasons.append("model from parameter")
                elif any(
                    isinstance(n, ast.Attribute)
                    and isinstance(n.value, ast.Name)
                    and n.value.id == "self"
                    for n in ast.walk(model_node)
                ):
                    reasons.append("model from self attribute")
            hit = self._chat_receiver(node.func)
            if hit and isinstance(hit[0], ast.Name) and hit[0].id in params:
                reasons.append("client from parameter")
            if reasons:
                by_fn.setdefault(fn, []).extend(reasons)
        for fn, reasons in by_fn.items():
            qn = ".".join(p for p in (self.qualname(fn), fn.name) if p)
            self.wrappers.append(
                Wrapper(self.file, qn, fn.lineno, "; ".join(dict.fromkeys(reasons)))
            )

    def run(self) -> None:
        self._collect_imports()
        self._collect_clients()
        self._collect_namespace_aliases()
        self._collect_method_aliases()
        self._collect_calls()
        self._collect_wrappers()


def _find_callers(trees: dict[str, ast.Module], wrappers: list[Wrapper]) -> None:
    by_name: dict[str, list[Wrapper]] = {}
    for w in wrappers:
        by_name.setdefault(w.name.split(".")[-1], []).append(w)
    if not by_name:
        return
    for file, tree in trees.items():
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            f = node.func
            name = (
                f.id
                if isinstance(f, ast.Name)
                else f.attr
                if isinstance(f, ast.Attribute)
                else None
            )
            for w in by_name.get(name or "", []):
                w.callers.append({"file": file, "line": node.lineno, "match": "by name"})


def scan_source(source: str, file: str = "<string>") -> ScanResult:
    result = ScanResult(root=file)
    tree = ast.parse(source, filename=file)
    ms = _ModuleScanner(tree, file)
    ms.run()
    result.files_scanned = 1
    result.clients, result.call_sites, result.wrappers = ms.clients, ms.calls, ms.wrappers
    _find_callers({file: tree}, result.wrappers)
    _sort(result)
    return result


def iter_python_files(root: Path):
    if root.is_file():
        yield root
        return
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for name in sorted(filenames):
            if name.endswith(".py"):
                yield Path(dirpath) / name


def scan_path(path: str | Path) -> ScanResult:
    root = Path(path)
    result = ScanResult(root=str(root))
    trees: dict[str, ast.Module] = {}
    for p in iter_python_files(root):
        rel = str(p.relative_to(root)) if root.is_dir() else p.name
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"), filename=rel)
        except (SyntaxError, UnicodeDecodeError) as e:
            result.errors.append({"file": rel, "error": f"{type(e).__name__}: {e}"})
            continue
        result.files_scanned += 1
        trees[rel] = tree
        ms = _ModuleScanner(tree, rel)
        ms.run()
        result.clients += ms.clients
        result.call_sites += ms.calls
        result.wrappers += ms.wrappers
    _find_callers(trees, result.wrappers)
    _sort(result)
    return result


def _sort(result: ScanResult) -> None:
    result.clients.sort(key=lambda c: (c.file, c.line))
    result.call_sites.sort(key=lambda c: (c.file, c.line))
    result.wrappers.sort(key=lambda w: (w.file, w.line))


def format_table(result: ScanResult) -> str:
    lines = [f"Scanned {result.files_scanned} files under {result.root}"]
    lines.append(f"Clients: {len(result.clients)}")
    for c in result.clients:
        lines.append(f"  {c.file}:{c.line}  {c.cls}  provider={c.provider}")
    lines.append(f"Call sites: {len(result.call_sites)}")
    for s in result.call_sites:
        model = s.model if s.model is not None else f"<dynamic: {s.model_expr}>"
        lines.append(
            f"  {s.file}:{s.line}  {s.api}  model={model}  stream={s.stream}  async={s.is_async}"
            f"  confidence={s.confidence}"
        )
        lines.append(f"      params: {', '.join(s.params) or '-'}")
        lines.append(f"      fields read: {', '.join(s.fields) or '-'}")
    lines.append(f"Wrappers: {len(result.wrappers)}")
    for w in result.wrappers:
        lines.append(f"  {w.file}:{w.line}  {w.name}  ({w.reason}); callers: {len(w.callers)}")
    for e in result.errors:
        lines.append(f"  parse error: {e['file']}: {e['error']}")
    return "\n".join(lines)
