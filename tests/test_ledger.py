import pytest

from o2c.ledger import HEADER, CapExceeded, Row, append_row, check_cap, read_rows, totals


def row(provider="anthropic", model="claude-haiku-5-5", cost=0.5, note="t"):
    return Row("scripts/x.py", provider, model, 5, 1000, 200, cost, "api_usage_x_price", note)


def test_header_and_append(tmp_path):
    p = tmp_path / "ledger.csv"
    append_row(row(), p)
    assert p.read_text().splitlines()[0] == ",".join(HEADER)
    (r,) = read_rows(p)
    assert r["provider"] == "anthropic" and r["cost_usd"] == "0.500000"
    assert r["project"] == "otc-kit"


def test_rejects_bad_values(tmp_path):
    with pytest.raises(ValueError):
        append_row(row(provider="openai"), tmp_path / "l.csv")
    with pytest.raises(ValueError):
        append_row(row(note="a,b"), tmp_path / "l.csv")


def test_caps_and_subcaps(tmp_path):
    p = tmp_path / "ledger.csv"
    append_row(row(cost=3.9), p)
    append_row(row("openrouter", "anthropic/claude-haiku-4.5", 1.40), p)
    append_row(row("openrouter", "openai/gpt-4.1-nano", 0.10), p)
    assert totals(p) == pytest.approx({"anthropic": 3.9, "openrouter": 1.5})
    check_cap("anthropic", "claude-haiku-5-5", 0.05, p)
    with pytest.raises(CapExceeded):
        check_cap("anthropic", "claude-haiku-5-5", 0.2, p)
    with pytest.raises(CapExceeded):
        check_cap("openrouter", "anthropic/claude-haiku-4.5", 0.2, p)  # old-route sub-cap $1.50
    check_cap("openrouter", "openai/gpt-4.1-nano", 2.0, p)
    with pytest.raises(CapExceeded):
        check_cap("openrouter", "openai/gpt-4.1-nano", 3.0, p)


def test_project_ledger_has_valid_header():
    from o2c.ledger import DEFAULT_LEDGER

    assert DEFAULT_LEDGER.read_text().splitlines()[0] == ",".join(HEADER)


def test_sonnet55_cache_reads_use_their_own_price():
    """Claude Code's reported costs for the two unaided sessions, from their token counts."""
    from o2c.pricing import cost_usd

    assert round(cost_usd("claude-sonnet-5-5", 32, 8638, 496912, 24534), 7) == 0.1974702
    assert round(cost_usd("claude-sonnet-5-5", 30, 9138, 580689, 36583), 7) == 0.2409664
    # Models without their own cache-read price keep 0.1x input.
    assert cost_usd("claude-haiku-4-5", 0, 0, 1_000_000, 0) == 0.1
