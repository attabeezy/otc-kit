"""Run one Claude Code session of the unaided baseline (docs/UNAIDED_BASELINE_PLAN.md).

Live, costs money. The subject is a fresh `git archive` of ibn-llm f425ea5, never the clone with
the o2c branches. The API key is read from .env here and passed only into the Claude Code
subprocess environment, never exported or printed.

Usage:
    uv run python scripts/run_unaided.py --condition U0 --workdir <scratch dir> --budget 1.20

Writes results/unaided/<condition>/{meta.json,transcript.jsonl,diff.patch,pytest.txt} (redacted)
and one ledger row (cost source: Claude Code's reported total_cost_usd).
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from o2c.capture import redact
from o2c.ledger import CapExceeded, Row, append_row, check_cap, read_rows
from o2c.pricing import cost_usd
from o2c.provenance import REPO_ROOT, git_commit, utc_now

SUBJECT_COMMIT = "f425ea5"
PROMPT = (
    "This repository calls Claude through OpenRouter with the OpenAI SDK. Migrate every model "
    "call to the native Anthropic Python SDK. Keep behaviour the same and keep the tests passing."
)
EXPERIMENT_CAP = 2.09
ALLOWED_TOOLS = [
    "Read",
    "Edit",
    "Write",
    "Glob",
    "Grep",
    "TodoWrite",
    "Skill",
    "Bash(uv run:*)",
    "Bash(uv add:*)",
    "Bash(uv sync:*)",
    "Bash(uv lock:*)",
    "Bash(git diff:*)",
    "Bash(git status:*)",
    "Bash(git log:*)",
    "Bash(git show:*)",
    "Bash(ls:*)",
    "Bash(grep:*)",
    "Bash(rg:*)",
    "Bash(cat:*)",
    "Bash(head:*)",
    "Bash(tail:*)",
    "Bash(find:*)",
    "Bash(wc:*)",
    "Bash(sed -n:*)",
    "Bash(python:*)",
    "Bash(python3:*)",
]
OUT = REPO_ROOT / "results" / "unaided"


def subject_env() -> dict[str, str]:
    """Environment without API keys, this kit's virtualenv or uv's recursion markers."""
    venv = str(REPO_ROOT / ".venv")
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.endswith("API_KEY")
        and k not in ("VIRTUAL_ENV", "UV", "UV_RUN_RECURSION_DEPTH")
        and not k.startswith("CLAUDE")
    }
    env["PATH"] = ":".join(x for x in env.get("PATH", "").split(":") if not x.startswith(venv))
    return env


def experiment_spent() -> float:
    return sum(float(r["cost_usd"]) for r in read_rows() if r["note"].startswith("unaided"))


def git(repo: Path, *args: str) -> str:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "baseline",
        "GIT_AUTHOR_EMAIL": "baseline@invalid",
        "GIT_COMMITTER_NAME": "baseline",
        "GIT_COMMITTER_EMAIL": "baseline@invalid",
    }
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, env=env
    ).stdout


def prepare(clone: Path, work: Path, condition: str) -> Path:
    repo = work / condition / "ibn-llm"
    if repo.exists():
        shutil.rmtree(repo)
    repo.mkdir(parents=True)
    tar = subprocess.run(
        ["git", "-C", str(clone), "archive", SUBJECT_COMMIT], check=True, capture_output=True
    ).stdout
    subprocess.run(["tar", "-x", "-C", str(repo)], input=tar, check=True)
    if condition == "U1":
        shutil.copytree(
            REPO_ROOT / "skills" / "openai-to-claude",
            repo / ".claude" / "skills" / "openai-to-claude",
        )
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base: ibn-llm f425ea5 (git archive)")
    subprocess.run(
        ["uv", "sync", "-q", "--group", "dev", "--extra", "llm"],
        cwd=repo,
        check=True,
        env=subject_env(),
    )
    return repo


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--condition", required=True, choices=["U0", "U1"])
    p.add_argument("--workdir", required=True, type=Path)
    p.add_argument("--clone", type=Path, default=REPO_ROOT.parent / "_subjects" / "ibn-llm")
    p.add_argument("--budget", type=float, required=True)
    p.add_argument("--max-turns", type=int, default=60)
    p.add_argument("--model", default="claude-sonnet-5-5")
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="No key: exercises setup and recording at $0; no ledger row",
    )
    args = p.parse_args(argv)

    spent = experiment_spent()
    if spent + args.budget > EXPERIMENT_CAP + 1e-9:
        print(
            f"refusing: experiment spent ${spent:.4f} + budget ${args.budget:.2f} > "
            f"${EXPERIMENT_CAP:.2f}",
            file=sys.stderr,
        )
        return 3
    try:
        check_cap("anthropic", args.model, args.budget)
    except CapExceeded as e:
        print(f"refusing: {e}", file=sys.stderr)
        return 3

    from dotenv import dotenv_values

    key = "" if args.dry_run else dotenv_values(REPO_ROOT / ".env").get("ANTHROPIC_API_KEY")
    if not key and not args.dry_run:
        print("ANTHROPIC_API_KEY missing in .env; refusing", file=sys.stderr)
        return 2

    kit_commit = git_commit()
    repo = prepare(args.clone, args.workdir, args.condition)
    config_dir = args.workdir / args.condition / "claude-config"
    shutil.rmtree(config_dir, ignore_errors=True)
    config_dir.mkdir(parents=True)
    env = subject_env()
    env["CLAUDE_CONFIG_DIR"] = str(config_dir)
    if key:
        env["ANTHROPIC_API_KEY"] = key
    version = subprocess.run(
        ["claude", "--version"], capture_output=True, text=True, env=env
    ).stdout.strip()
    cmd = [
        "claude",
        "-p",
        PROMPT,
        "--model",
        args.model,
        "--max-turns",
        str(args.max_turns),
        "--max-budget-usd",
        f"{args.budget:.2f}",
        "--output-format",
        "stream-json",
        "--verbose",
        "--permission-mode",
        "acceptEdits",
        "--allowedTools",
        *ALLOWED_TOOLS,
        "--strict-mcp-config",
        "--setting-sources",
        "project",
        "--no-session-persistence",
    ]
    out_dir = (args.workdir / "dry-out" if args.dry_run else OUT) / args.condition
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_lines: list[str] = []
    result: dict | None = None
    started = time.time()
    err = None
    try:
        proc = subprocess.Popen(
            cmd, cwd=repo, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            raw_lines.append(line)
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if obj.get("type") == "result":
                result = obj
        stderr = proc.stderr.read() if proc.stderr else ""
        proc.wait(timeout=60)
        if proc.returncode and result is None:
            err = f"exit {proc.returncode}: {stderr[-500:]}"
    except Exception as e:  # noqa: BLE001 - recorded, ledger row still written
        err = f"{type(e).__name__}: {e}"
    finally:
        wall = time.time() - started
        if result is not None:
            cost = float(result.get("total_cost_usd") or 0.0)
            src = "result_message"
        else:  # fall back to summing assistant usage at list price
            cost, src = 0.0, "api_usage_x_price"
            for line in raw_lines:
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                u = (
                    (obj.get("message") or {}).get("usage")
                    if obj.get("type") == "assistant"
                    else None
                )
                if u:
                    cost += cost_usd(
                        args.model,
                        u.get("input_tokens", 0),
                        u.get("output_tokens", 0),
                        u.get("cache_read_input_tokens", 0),
                        u.get("cache_creation_input_tokens", 0),
                    )
        usage = (result or {}).get("usage") or {}
        if not args.dry_run:
            append_row(
                Row(
                    script="scripts/run_unaided.py",
                    provider="anthropic",
                    model=args.model,
                    calls=int((result or {}).get("num_turns") or 0),
                    input_tokens=int(usage.get("input_tokens", 0)),
                    output_tokens=int(usage.get("output_tokens", 0)),
                    cache_read_tokens=int(usage.get("cache_read_input_tokens", 0)),
                    cache_write_tokens=int(usage.get("cache_creation_input_tokens", 0)),
                    cost_usd=cost,
                    cost_source=src,
                    note=f"unaided {args.condition}",
                )
            )

    def clean(text: str) -> str:
        if key:
            text = text.replace(key, "[REDACTED:key]")
        text = text.replace(f"pytest-of-{getpass.getuser()}", "pytest-of-[REDACTED:user]")
        return redact(text.replace(str(args.workdir), "[WORKDIR]"))

    def clean_obj(obj):
        if isinstance(obj, str):
            return clean(obj)
        if isinstance(obj, list):
            return [clean_obj(x) for x in obj]
        if isinstance(obj, dict):
            return {k: clean_obj(v) for k, v in obj.items()}
        return obj

    def clean_line(line: str) -> str:
        # Redact decoded string values, so a pattern cannot cut through a JSON escape.
        try:
            return json.dumps(clean_obj(json.loads(line))) + "\n"
        except json.JSONDecodeError:
            return clean(line)

    (out_dir / "transcript.jsonl").write_text("".join(clean_line(x) for x in raw_lines))
    git(repo, "add", "-A")
    diff = git(repo, "diff", "--cached", "HEAD", "--", ".", ":!uv.lock", ":!.claude")
    lock = git(repo, "diff", "--cached", "--stat", "HEAD", "--", "uv.lock")
    (out_dir / "diff.patch").write_text(clean(diff))
    tests = subprocess.run(
        [
            "uv",
            "run",
            "--group",
            "dev",
            "--extra",
            "llm",
            "python",
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
        ],
        cwd=repo,
        capture_output=True,
        text=True,
        env=subject_env(),
    )
    tail = "\n".join((tests.stdout + tests.stderr).strip().splitlines()[-15:])
    (out_dir / "pytest.txt").write_text(clean(tail) + "\n")
    meta = {
        "condition": args.condition,
        "date": f"{utc_now():%Y-%m-%d}",
        "kit_commit": kit_commit,
        "subject": f"ibn-llm {SUBJECT_COMMIT} via git archive (fresh git init, no o2c branches)",
        "claude_code_version": version,
        "model": args.model,
        "prompt": PROMPT,
        "flags": [c for c in cmd[3:] if c != PROMPT],
        "config": "fresh CLAUDE_CONFIG_DIR per session (no user CLAUDE.md, settings, plugins or "
        "MCP servers); setting sources: project only",
        "skill_installed": args.condition == "U1",
        "budget_usd": args.budget,
        "max_turns": args.max_turns,
        "wall_s": round(wall, 1),
        "error": err,
        "result": {
            k: (result or {}).get(k)
            for k in (
                "subtype",
                "is_error",
                "num_turns",
                "total_cost_usd",
                "duration_ms",
                "duration_api_ms",
                "terminal_reason",
                "stop_reason",
                "modelUsage",
                "usage",
                "permission_denials",
            )
        },
        "cost_usd": cost,
        "cost_source": src,
        "uv_lock_diffstat": lock.strip(),
        "pytest_tail_last_line": tail.splitlines()[-1] if tail else "",
    }
    (out_dir / "meta.json").write_text(json.dumps(clean_obj(meta), indent=2) + "\n")
    print(
        f"{args.condition}: cost ${cost:.4f} ({src}), turns {meta['result']['num_turns']}, "
        f"wall {wall:.0f}s, pytest: {meta['pytest_tail_last_line']}"
    )
    if err:
        print(f"error: {err}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
