"""Rules (deterministic transforms) and report rendering. Inputs are hand-written source snippets
and the labelled scanner fixtures; nothing calls a model."""

import ast
import subprocess
import sys
from pathlib import Path

import pytest

from o2c.report import render_migration, render_results
from o2c.rules import (
    Edit,
    apply_edits,
    apply_source,
    importers_of,
    native_model_id,
    plan_path,
    plan_source,
)
from o2c.scanner import scan_source

FIXTURES = Path(__file__).parent / "fixtures" / "scanner"

OPENROUTER_SNIPPET = """import os
import openai

MODEL = "anthropic/claude-haiku-4.5"


def ask(q):
    client = openai.OpenAI(
        api_key=os.environ["OPENROUTER_API_KEY"],
        base_url="https://openrouter.ai/api/v1",
    )
    resp = client.chat.completions.create(
        model=MODEL,
        temperature=0,
        messages=[
            {"role": "system", "content": "Be brief."},
            {"role": "user", "content": q},
        ],
        stop=["END"],
    )
    used = resp.usage.prompt_tokens
    return resp.choices[0].message.content.strip(), used
"""


def kinds(plan):
    return {(a.kind, a.target) for a in plan.all_actions()}


def test_native_model_id():
    assert native_model_id("anthropic/claude-haiku-4.5", None) == "claude-haiku-4-5"
    assert native_model_id("anthropic/claude-sonnet-4", None) == "claude-sonnet-4"
    assert native_model_id("claude-haiku-5-5", None) == "claude-haiku-5-5"
    assert native_model_id("gpt-4.1-nano", "claude-haiku-5-5") == "claude-haiku-5-5"
    assert native_model_id("gpt-4.1-nano", None) is None
    assert native_model_id(None, "claude-haiku-5-5") is None


def test_openrouter_snippet_converts_fully():
    plan = plan_source(OPENROUTER_SNIPPET, "x.py")
    assert [s.status for s in plan.sites] == ["auto"]
    out = apply_source(OPENROUTER_SNIPPET, plan)
    assert 'MODEL = "claude-haiku-4-5"' in out
    assert "import anthropic" in out
    assert "client = anthropic.Anthropic()" in out
    assert "client.messages.create(" in out
    assert "temperature" not in out
    assert "stop_sequences=" in out
    assert 'system="Be brief."' in out
    assert '"role": "system"' not in out
    assert "resp.usage.input_tokens" in out
    assert '"".join(b.text for b in resp.content if b.type == "text").strip()' in out
    assert "OPENROUTER_API_KEY" not in out
    assert scan_source(out, "x.py").call_sites == []
    # Untouched lines keep their formatting.
    assert '            {"role": "user", "content": q},\n' in out


def test_max_tokens_added_when_missing():
    src = (
        "from openai import OpenAI\nc = OpenAI()\n"
        "r = c.chat.completions.create(model='gpt-4o',"
        " messages=[{'role': 'user', 'content': 'x'}])\n"
    )
    plan = plan_source(src, "x.py", target_model="claude-haiku-5-5")
    out = apply_source(src, plan)
    assert "max_tokens=4096, messages=" in out
    assert 'model="claude-haiku-5-5"' in out


def test_stop_conditions_block_application():
    src = (
        "from openai import OpenAI\nc = OpenAI()\n"
        "r = c.chat.completions.create(model='gpt-4o', n=3, logprobs=True, max_tokens=5,"
        " messages=[{'role': 'user', 'content': 'x'}])\n"
    )
    plan = plan_source(src, "x.py", target_model="claude-haiku-5-5")
    assert plan.sites[0].status == "blocked"
    assert ("stop", "n") in kinds(plan) and ("stop", "logprobs") in kinds(plan)
    assert apply_source(src, plan) == src


def test_judgement_cases_are_assist():
    src = (
        "from openai import OpenAI\nc = OpenAI()\n"
        "def f(m, msgs, tools):\n"
        "    r = c.chat.completions.create(model=m, messages=msgs, tools=tools,"
        " response_format={'type': 'json_object'}, stream=True, max_tokens=5)\n"
        "    return r.choices[0].finish_reason\n"
    )
    plan = plan_source(src, "x.py")
    k = kinds(plan)
    for target in ("model", "messages", "tools", "response_format", "stream"):
        assert ("assist", target) in k
    assert ("assist", "choices[0].finish_reason") in k


def test_client_used_for_other_endpoints_is_not_converted():
    plan = plan_source((FIXTURES / "f26_negative_other_endpoints.py").read_text(), "f26.py")
    assert [a.kind for a in plan.clients] == ["assist"]
    assert not plan.appliable


def test_module_level_default_client_is_assist():
    plan = plan_source(
        (FIXTURES / "f12_module_level_client.py").read_text(),
        "f12.py",
        target_model="claude-haiku-5-5",
    )
    assert ("assist", "call") in kinds(plan)


def test_kwargs_passthrough_gets_no_max_tokens():
    plan = plan_source((FIXTURES / "f24_kwargs_dict.py").read_text(), "f24.py")
    assert ("auto", "max_tokens") not in kinds(plan)


@pytest.mark.parametrize("path", sorted(FIXTURES.glob("f*.py")), ids=lambda p: p.name)
def test_rules_never_produce_invalid_python(path):
    src = path.read_text()
    plan = plan_source(src, path.name, target_model="claude-haiku-5-5")
    out = apply_source(src, plan)  # raises if the result does not parse
    ast.parse(out)
    if out != src and all(s.status == "auto" for s in plan.sites):
        assert [c for c in scan_source(out, path.name).call_sites] == []


def test_overlapping_edits_raise():
    with pytest.raises(ValueError):
        apply_edits("abcdef", [Edit(0, 3, "x"), Edit(2, 4, "y")])


def test_plan_path_stops_without_tests(tmp_path):
    (tmp_path / "app.py").write_text(OPENROUTER_SNIPPET)
    plans = plan_path(tmp_path)
    assert plans[0].sites[0].status == "blocked"
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_app.py").write_text("from app import ask\n")
    plans = plan_path(tmp_path)
    assert plans[0].sites[0].status == "auto"
    assert plans[0].sites[0].tests == ["tests/test_app.py"]


def test_render_migration_lists_sites_and_checks(tmp_path):
    (tmp_path / "app.py").write_text(OPENROUTER_SNIPPET)
    md = render_migration(plan_path(tmp_path), "Plan", "fixture tree", None)
    assert "| 1 | `app.py:" in md
    assert "Stop and ask (high risk): 1" in md
    assert "stop_reason" in md


def test_render_results_from_records():
    def rec(arm, item, out, correct, cost_model="claude-haiku-5-5"):
        return {
            "arm": arm,
            "rep": 0,
            "item_id": item,
            "output": out,
            "error": None,
            "error_type": None,
            "grade": {"correct": correct},
            "calls": [
                {
                    "provider": "anthropic",
                    "latency_s": 1.0,
                    "error": None,
                    "request": {"model": cost_model},
                    "response": {
                        "stop_reason": "end_turn",
                        "usage": {"input_tokens": 100, "output_tokens": 10},
                    },
                }
            ],
        }

    records = {
        "A": [rec("A", "i1", {"x": 1}, True), rec("A", "i2", {"x": 2}, True)],
        "B": [rec("B", "i1", {"x": 1}, True), rec("B", "i2", {"x": 3}, False)],
    }
    md = render_results(records, "R", "fixture records", [("A", "B")])
    assert "identical parsed output on 1 of 2 items" in md
    assert "| i2 | True | False |" in md
    assert "| A r0 | 2 |" in md


def test_cli_plan_runs_offline(tmp_path):
    (tmp_path / "app.py").write_text(OPENROUTER_SNIPPET)
    out = tmp_path / "MIGRATION.md"
    r = subprocess.run(
        [sys.executable, "-m", "o2c.cli", "plan", str(tmp_path), "--out", str(out)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode == 0, r.stderr
    assert out.read_text().startswith("# Migration plan")


REPOS = Path(__file__).parent / "fixtures" / "repos"


def test_shared_client_is_not_converted_alone():
    """Reviewer probe: converting pkg/llm.py's client would break pkg/use.py, which imports it."""
    plans = {fp.file: fp for fp in plan_path(REPOS / "shared_client")}
    llm = plans["pkg/llm.py"]
    assert [a.kind for a in llm.clients] == ["assist"]
    assert "pkg/use.py" in llm.clients[0].change
    assert not llm.appliable
    assert plans["pkg/ok.py"].appliable  # a local client still converts


def test_importers_of_handles_from_and_module_imports(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "llm.py").write_text("from openai import OpenAI\nclient = OpenAI()\n")
    (tmp_path / "a.py").write_text("import pkg.llm\npkg.llm.client.chat\n")
    (tmp_path / "b.py").write_text("from pkg import llm as L\nL.client\n")
    (tmp_path / "pkg" / "c.py").write_text("from .llm import client\n")
    (tmp_path / "d.py").write_text("x = 'pkg.llm.client'\n")
    trees = {
        p: ast.parse((tmp_path / p).read_text())
        for p in ["pkg/llm.py", "a.py", "b.py", "pkg/c.py", "d.py"]
    }
    assert importers_of(trees, "pkg/llm.py", "client") == ["a.py", "b.py", "pkg/c.py"]


def test_developer_role_and_metadata():
    """Reviewer probe: developer messages and arbitrary metadata were rated auto but would 400."""
    src = (REPOS / "roles_metadata" / "m.py").read_text()
    plan = plan_source(src, "m.py")
    by_fn = {s.function: s for s in plan.sites}
    assert ("assist", "metadata") in {(a.kind, a.target) for a in by_fn["f"].actions}
    assert ("assist", "user") in {(a.kind, a.target) for a in by_fn["g"].actions}
    assert ("assist", "messages") in {(a.kind, a.target) for a in by_fn["g"].actions}
    assert by_fn["h"].status == "auto" and by_fn["k"].status == "auto"
    from o2c.rules import apply_edits

    out = apply_edits(src, [e for a in plan.all_actions() if a.kind == "auto" for e in a.edits])
    assert 'system="be brief"' in out
    assert 'system="a\\n\\nb"' in out
    assert 'system="\\n\\n".join([SYS, "b"])' in out
    assert '"role": "developer"' not in out
    assert 'metadata={"user_id": "u"}' in out


def test_apply_leaves_files_with_open_assist_items():
    """Reviewer probe: --apply wrote a file whose finish_reason/total_tokens reads then crashed."""
    src = (REPOS / "partial" / "w.py").read_text()
    plan = plan_source(src, "w.py", target_model="claude-haiku-4-5")
    assert plan.appliable and plan.sites[0].status == "needs_assist"
    assert apply_source(src, plan) == src
    assert "messages.create" in apply_source(src, plan, allow_partial=True)


def test_cli_apply_refuses_partial_files(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    (repo / "w.py").write_text((REPOS / "partial" / "w.py").read_text())
    (repo / "tests").mkdir()
    (repo / "tests" / "test_w.py").write_text("from w import run\n\n\ndef test_x():\n    run\n")
    git = ["git", "-C", str(repo)]
    subprocess.run([*git, "init", "-q", "-b", "work"], check=True)
    cmd = [
        sys.executable,
        "-m",
        "o2c.cli",
        "plan",
        str(repo),
        "--target-model",
        "claude-haiku-4-5",
        "--apply",
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr
    assert "skipped w.py: 2 assist items open" in r.stdout
    assert "chat.completions" in (repo / "w.py").read_text()
    r = subprocess.run([*cmd, "--allow-partial"], capture_output=True, text=True, check=False)
    assert "assist items remain" in r.stdout
    assert "messages.create" in (repo / "w.py").read_text()


def test_test_gate_needs_an_import_not_a_word(tmp_path):
    """Reviewer finding: any word match in any test file passed the gate (e.g. subprocess.run)."""
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "job.py").write_text(
        "from openai import OpenAI\nclient = OpenAI()\n\n\ndef run(q):\n"
        "    r = client.chat.completions.create(model='gpt-4o', max_tokens=5,"
        " messages=[{'role': 'user', 'content': q}])\n    return r.choices[0].message.content\n"
    )
    t = tmp_path / "tests"
    t.mkdir()
    (t / "test_other.py").write_text(
        "import subprocess\n# run is tested elsewhere\n\n\ndef test_x():\n"
        "    subprocess.run(['true'])\n    assert 'run'\n"
    )
    assert plan_path(tmp_path, "claude-haiku-4-5")[0].sites[0].tests == []
    (t / "test_mod.py").write_text("import pkg.job\n\n\ndef test_x():\n    pkg.job.run\n")
    (t / "test_from.py").write_text("from pkg import job as j\n\n\ndef test_x():\n    j.run\n")
    (t / "test_direct.py").write_text("from pkg.job import run\n")
    (t / "test_wrong_attr.py").write_text("import pkg.job\n\n\ndef test_x():\n    pkg.job.client\n")
    tests = plan_path(tmp_path, "claude-haiku-4-5")[0].sites[0].tests
    assert tests == ["tests/test_direct.py", "tests/test_from.py", "tests/test_mod.py"]


def test_responses_api_is_a_stop_and_aliases_are_assist():
    """Reviewer finding: Responses API calls were ignored; aliased chains must not be renamed."""
    for name, kind in [
        ("f34_responses_api.py", "stop"),
        ("f31_with_raw_response.py", "assist"),
        ("f32_chat_alias.py", "assist"),
        ("f33_completions_alias.py", "assist"),
    ]:
        plan = plan_source((FIXTURES / name).read_text(), name, target_model="claude-haiku-4-5")
        assert (kind, "call") in kinds(plan), name
