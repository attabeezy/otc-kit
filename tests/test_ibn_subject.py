"""ibn-llm arm runner tests.

Model responses are fakes built from the gold labels (tests/fakes.py); nothing calls a network.
Tests that exercise the real ibn-llm code need the clone at ../_subjects/ibn-llm and are skipped
without it. The other tests use a throwaway git repo with a minimal stand-in parser module.
"""

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
from fakes import anthropic_response, openai_response

from o2c.capture import JsonlSink, RecordingAnthropicClient, RecordingOpenAIClient, load_records
from o2c.estimate import estimate_arm, tokens_from_chars
from o2c.parity import agreement, arm_metrics
from o2c.subjects.ibn_llm import (
    ARMS,
    SHARED_CONFIG,
    classify,
    load_grader,
    load_items,
    load_subject_module,
    replay_factory,
    run_arm,
)

CLONE = Path(__file__).resolve().parents[2] / "_subjects" / "ibn-llm"
needs_clone = pytest.mark.skipif(not (CLONE / ".git").exists(), reason="ibn-llm clone not present")


def test_arms_definition():
    assert len(ARMS) == 8  # 6 sweep arms + 2 unaided-baseline arms
    assert {a.case for a in ARMS.values()} == {"vendor", "native"}
    v2, n3 = ARMS["V2_haiku55_native"], ARMS["N3_new_code_haiku55"]
    assert (v2.ref, v2.model, v2.code) == (n3.ref, n3.model, n3.code)
    assert SHARED_CONFIG == {"V2_haiku55_native": "N3_new_code_haiku55"}
    assert ARMS["N1_old_route_haiku45"].model == "anthropic/claude-haiku-4.5"
    assert ARMS["N2_new_code_haiku45"].model == "claude-haiku-4-5"
    assert ARMS["V1_openai_source"].provider == "openrouter"


def test_input_set_counts():
    items = load_items()
    assert len(items) == 202 and len({i["item_id"] for i in items}) == 202
    assert len(load_items(headline_only=True)) == 178


def test_tokenizer_factor():
    assert tokens_from_chars(400, "claude-haiku-4-5") == 100
    assert tokens_from_chars(400, "claude-haiku-5-5") == 130


def _gold_server(items, kind, stop="end_turn", thinking=True):
    """Fake client class: answers each request with the gold rule for its intent."""
    by_intent = {i["intent"]: i for i in items}

    def answer(user_text):
        intent = user_text.split("Intent: ")[-1].split("\nController:")[0]
        return json.dumps(by_intent[intent]["expected"])

    if kind == "old":

        class C:
            def __init__(self, **kw):
                def create(**req):
                    return openai_response(answer(req["messages"][-1]["content"]))

                self.chat = SimpleNamespace(completions=SimpleNamespace(create=create))

        return lambda *a, **kw: RecordingOpenAIClient(C(**kw), "openrouter")

    class A:
        def __init__(self, **kw):
            def create(**req):
                blocks = [("thinking", "")] if thinking else []
                if stop == "max_tokens":
                    return anthropic_response(blocks, stop="max_tokens", out=req["max_tokens"])
                return anthropic_response(
                    blocks + [("text", answer(req["messages"][-1]["content"]))]
                )

            self.messages = SimpleNamespace(create=create)

    return lambda *a, **kw: RecordingAnthropicClient(A(**kw))


@needs_clone
def test_real_old_and_new_code_with_gold_fakes_then_replay(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "dummy-not-used")
    items = [i for i in load_items(headline_only=True) if i["gold_semantically_canonical"]][:6]
    grade = load_grader(CLONE)
    out = {}
    for arm_id in ("N1_old_route_haiku45", "N2_new_code_haiku45", "N3_new_code_haiku55"):
        arm = ARMS[arm_id]
        module = load_subject_module(CLONE, arm.ref)
        sink = JsonlSink(tmp_path / f"{arm_id}.jsonl")
        run_arm(arm, module, items, 1, "t", sink, grade, _gold_server(items, arm.code))
        out[arm_id] = load_records(sink.path)
        m = arm_metrics(out[arm_id], classify)[0]
        assert (m.n, m.parsed, m.correct, m.graded, m.truncated) == (6, 6, 6, 6, 0)
    new_req = out["N3_new_code_haiku55"][0]["calls"][0]["request"]
    assert new_req["model"] == "claude-haiku-5-5" and new_req["output_config"] == {"effort": "low"}
    old_req = out["N1_old_route_haiku45"][0]["calls"][0]["request"]
    assert old_req["response_format"] == {"type": "json_object"} and old_req["max_tokens"] == 512
    assert agreement(out["N1_old_route_haiku45"], out["N2_new_code_haiku45"])["agree"] == 6

    # Replay N2 from its own records: same outputs, no network.
    arm = ARMS["N2_new_code_haiku45"]
    module = load_subject_module(CLONE, arm.ref)
    sink = JsonlSink(tmp_path / "replay.jsonl")
    run_arm(arm, module, items, 1, "r", sink, grade, replay_factory(arm, out[arm.arm_id]))
    assert agreement(out[arm.arm_id], load_records(sink.path))["agree"] == 6


@needs_clone
def test_real_new_code_truncation_is_counted(tmp_path):
    items = load_items()[:3]
    arm = ARMS["N3_new_code_haiku55"]
    module = load_subject_module(CLONE, arm.ref)
    sink = JsonlSink(tmp_path / "t.jsonl")
    server = _gold_server(items, "new", stop="max_tokens")
    run_arm(arm, module, items, 1, "t", sink, load_grader(CLONE), server)
    recs = load_records(sink.path)
    m = arm_metrics(recs, classify)[0]
    assert (m.truncated, m.parsed, m.correct) == (3, 0, 0)
    assert "truncated" in recs[0]["error"]


@needs_clone
def test_estimate_uses_arm_settings():
    items = load_items()[:10]
    old = estimate_arm(ARMS["N1_old_route_haiku45"], items, 1, CLONE)
    new = estimate_arm(ARMS["N3_new_code_haiku55"], items, 1, CLONE)
    assert old["max_tokens"] == 512 and new["max_tokens"] == 4096
    assert new["input_tokens"] > old["input_tokens"]  # 1.3x tokenizer factor
    assert new["cost_usd"]["low"] < new["cost_usd"]["mid"] < new["cost_usd"]["high"]


def test_load_subject_module_from_git_ref(tmp_path):
    repo = tmp_path / "subj"
    (repo / "src" / "parser").mkdir(parents=True)
    (repo / "src" / "parser" / "intent_parser.py").write_text(
        "from dotenv import load_dotenv\nload_dotenv()\nVALUE = 'v1'\n"
    )
    run = lambda *a: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)  # noqa: E731
    run("init", "-q")
    run("-c", "user.name=t", "-c", "user.email=t@t", "add", ".")
    run("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "v1")
    (repo / "src" / "parser" / "intent_parser.py").write_text("VALUE = 'v2'\n")
    assert load_subject_module(repo, "HEAD").VALUE == "v1"


@needs_clone
def test_run_script_replay_mode_offline(tmp_path, capsys):
    import importlib.util

    items = load_items()[:4]
    arm = ARMS["N2_new_code_haiku45"]
    module = load_subject_module(CLONE, arm.ref)
    rec_path = tmp_path / "recorded.jsonl"
    run_arm(arm, module, items, 1, "rec", JsonlSink(rec_path), None, _gold_server(items, "new"))
    spec = importlib.util.spec_from_file_location(
        "run_ibn_arm", Path(__file__).resolve().parents[1] / "scripts" / "run_ibn_arm.py"
    )
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    out = tmp_path / "replayed.jsonl"
    argv = ["--arm", arm.arm_id, "--clone", str(CLONE), "--limit", "4", "--replay", str(rec_path)]
    assert script.main([*argv, "--out", str(out), "--sweep-id", "rp"]) == 0
    assert "| Correct vs labels | 4 of 4 (100%) |" in capsys.readouterr().out
    assert agreement(load_records(rec_path), load_records(out))["agree"] == 4
