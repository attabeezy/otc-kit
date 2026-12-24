"""Capture, replay and parity tests. All model responses are hand-written fakes (tests/fakes.py)."""

import json
import types

import pytest
from fakes import FakeAnthropic, FakeOpenAI, anthropic_response, openai_response

from o2c.capture import (
    JsonlSink,
    RecordingAnthropicClient,
    RecordingOpenAIClient,
    ReplayAnthropicClient,
    ReplayMiss,
    ReplayOpenAIClient,
    RunMeta,
    load_records,
    normalize_anthropic,
    patch_client,
    redact,
    request_hash,
    run_item,
)
from o2c.parity import agreement, arm_metrics, render_table


def make_module(cls_name, cls):
    return types.SimpleNamespace(**{cls_name: cls})


def old_code(mod, intent):
    """Shape of ibn-llm's translate_intent: builds its client inside the function."""
    client = mod.OpenAI(api_key="sk-or-secretsecret", base_url="https://openrouter.ai/api/v1")
    r = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        max_tokens=512,
        messages=[{"role": "system", "content": "s"}, {"role": "user", "content": intent}],
    )
    return json.loads(r.choices[0].message.content)


def new_code(mod, intent, model="claude-haiku-5-5"):
    client = mod.Anthropic()
    r = client.messages.create(
        model=model,
        max_tokens=512,
        system="s",
        messages=[{"role": "user", "content": intent}],
    )
    text = "".join(b.text for b in r.content if b.type == "text")
    return json.loads(text)


def capture_old(items):
    mod = make_module("OpenAI", FakeOpenAI)
    recs = []
    with patch_client(mod, "OpenAI", lambda c: RecordingOpenAIClient(c, "openrouter")):
        for i, intent in items:
            recs.append(
                run_item(i, lambda intent=intent: old_code(mod, intent), RunMeta("s1", "A_old"))
            )
    return recs


def test_capture_records_request_response_and_drops_api_key():
    FakeOpenAI.queue = [openai_response('{"a": 1}', prompt=120, completion=8, cost=0.0002)]
    (rec,) = capture_old([("x1", "intent one")])
    assert rec["output"] == {"a": 1} and rec["error"] is None
    (call,) = rec["calls"]
    assert call["provider"] == "openrouter"
    assert "api_key" not in json.dumps(call["request"])
    assert call["response"]["stop_reason"] == "end_turn"
    assert call["response"]["usage"]["input_tokens"] == 120
    assert call["request_sha256"] == request_hash(call["request"])


def test_capture_records_errors_and_truncation():
    FakeOpenAI.queue = [openai_response('{"a": ', finish="length")]
    (rec,) = capture_old([("x1", "i")])
    assert rec["error_type"] == "JSONDecodeError"
    assert rec["calls"][0]["response"]["stop_reason"] == "max_tokens"


def test_thinking_only_response_normalises_to_empty_text():
    msg = anthropic_response([("thinking", "")], stop="max_tokens", out=512)
    n = normalize_anthropic(msg)
    assert n["text"] == "" and n["content_types"] == ["thinking"]
    assert n["stop_reason"] == "max_tokens"


def test_replay_reproduces_output_and_misses_raise():
    FakeOpenAI.queue = [openai_response('{"a": 1}'), openai_response('{"b": 2}')]
    recs = capture_old([("x1", "one"), ("x2", "two")])
    replay = ReplayOpenAIClient(recs)
    mod = make_module("OpenAI", lambda **kw: replay)
    assert old_code(mod, "two") == {"b": 2}
    with pytest.raises(ReplayMiss):
        old_code(mod, "never recorded")


def test_replay_anthropic_reads_blocks_by_type():
    mod = make_module("Anthropic", FakeAnthropic)
    FakeAnthropic.queue = [anthropic_response([("thinking", ""), ("text", '{"ok": true}')])]
    with patch_client(mod, "Anthropic", RecordingAnthropicClient):
        rec = run_item("x1", lambda: new_code(mod, "i"), RunMeta("s1", "B_new"))
    assert rec["output"] == {"ok": True}
    assert rec["calls"][0]["response"]["content_types"] == ["thinking", "text"]
    replay = ReplayAnthropicClient([rec])
    assert new_code(make_module("Anthropic", lambda **kw: replay), "i") == {"ok": True}


def test_sink_redacts_secrets_email_and_home(tmp_path):
    sink = JsonlSink(tmp_path / "r.jsonl")
    sink.write({"note": "key sk-ant-abc123_x and a@b.org", "path": "/home/someone/x"})
    text = (tmp_path / "r.jsonl").read_text()
    assert "sk-ant-abc123" not in text and "a@b.org" not in text
    assert "[REDACTED:anthropic_key]" in text and "[REDACTED:email]" in text
    assert redact("/home/someone/x", home="/home/someone") == "[REDACTED:home]/x"
    assert load_records(tmp_path / "r.jsonl")[0]["note"].startswith("key [REDACTED")


def test_parity_metrics_and_agreement():
    FakeOpenAI.queue = [
        openai_response('{"a": 1}', prompt=1000, completion=100),
        openai_response('{"a": 2}', prompt=1000, completion=100),
        openai_response("not json", prompt=1000, completion=100),
    ]
    old = capture_old([("x1", "1"), ("x2", "2"), ("x3", "3")])
    mod = make_module("Anthropic", FakeAnthropic)
    FakeAnthropic.queue = [
        anthropic_response([("thinking", ""), ("text", '{"a": 1}')], inp=1300, out=300),
        anthropic_response([("thinking", "")], stop="max_tokens", inp=1300, out=512),
        anthropic_response([], stop="refusal", inp=1300, out=5),
    ]
    new = []
    with patch_client(mod, "Anthropic", RecordingAnthropicClient):
        for i in ("x1", "x2", "x3"):
            r = run_item(i, lambda: new_code(mod, "q"), RunMeta("s1", "C_haiku55"))
            r["grade"] = {"correct": i == "x1"}
            new.append(r)
    m_old, m_new = arm_metrics(old)[0], arm_metrics(new)[0]
    assert (m_old.n, m_old.parsed, m_old.graded) == (3, 2, 0)
    assert m_old.cost_usd == pytest.approx(3 * (1000 * 1.0 + 100 * 5.0) / 1e6)
    assert (m_new.parsed, m_new.correct, m_new.graded) == (1, 1, 3)
    assert (m_new.truncated, m_new.refusals) == (1, 1)
    assert m_new.cost_usd == pytest.approx((3900 * 0.10 + (300 + 512 + 5) * 0.50) / 1e6)
    ag = agreement(old, new)
    assert (ag["compared"], ag["agree"], ag["disagree_items"]) == (3, 1, ["x2", "x3"])
    table = render_table([m_old, m_new])
    assert "| Parse success | 2 of 3 (66.7%) | 1 of 3 (33.3%) |" in table
