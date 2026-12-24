"""Parity metrics over captured item records (spec sec. 8).

Per arm and repetition: parse success, schema validity, correctness against labels, truncation and
refusal counts, call errors, latency, tokens and cost per item. Between two arms: exact agreement
of parsed outputs per item, with the disagreeing item IDs listed for hand review.
"""

from __future__ import annotations

import json
import statistics
from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field

from o2c.pricing import PRICES, cost_usd

Classifier = Callable[[dict], dict]


def default_classify(record: dict) -> dict:
    """Generic outcome: parsed and schema-valid when the code returned without error."""
    ok = record.get("error") is None and record.get("output") is not None
    call_error = any(c.get("error") for c in record.get("calls", []))
    return {"parsed": ok, "schema_valid": ok, "call_error": call_error}


@dataclass
class ArmMetrics:
    arm: str
    rep: int
    n: int = 0
    parsed: int = 0
    schema_valid: int = 0
    graded: int = 0
    correct: int = 0
    truncated: int = 0
    refusals: int = 0
    call_errors: int = 0
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    cost_usd: float = 0.0
    cost_source: str = "api_usage_x_price"
    unpriced_calls: int = 0
    latencies_s: list[float] = field(default_factory=list)

    def summary(self) -> dict:
        lat = sorted(self.latencies_s)
        return {
            "median_latency_s": statistics.median(lat) if lat else None,
            "p90_latency_s": lat[min(len(lat) - 1, int(0.9 * len(lat)))] if lat else None,
            "max_latency_s": lat[-1] if lat else None,
            "mean_input_tokens": self.input_tokens / self.n if self.n else None,
            "mean_output_tokens": self.output_tokens / self.n if self.n else None,
            "cost_per_item_usd": self.cost_usd / self.n if self.n else None,
        }


def _call_cost(call: dict) -> tuple[float | None, str]:
    resp = call.get("response")
    if not resp:
        return 0.0, "api_usage_x_price"
    if call["provider"] == "openrouter" and resp.get("provider_cost_usd") is not None:
        return float(resp["provider_cost_usd"]), "openrouter_usage"
    model = call["request"].get("model")
    if model not in PRICES:
        return None, "api_usage_x_price"
    u = resp["usage"]
    return (
        cost_usd(
            model,
            u["input_tokens"],
            u["output_tokens"],
            u.get("cache_read_input_tokens", 0),
            u.get("cache_creation_input_tokens", 0),
        ),
        "api_usage_x_price",
    )


def arm_metrics(
    records: Iterable[dict], classify: Classifier = default_classify
) -> list[ArmMetrics]:
    groups: dict[tuple[str, int], ArmMetrics] = {}
    sources: dict[tuple[str, int], set] = defaultdict(set)
    for rec in records:
        key = (rec["arm"], rec.get("rep", 0))
        m = groups.setdefault(key, ArmMetrics(arm=key[0], rep=key[1]))
        m.n += 1
        c = classify(rec)
        m.parsed += int(c["parsed"])
        m.schema_valid += int(c["schema_valid"])
        g = rec.get("grade")
        if isinstance(g, dict) and g.get("correct") is not None:
            m.graded += 1
            m.correct += int(bool(g["correct"]))
        calls = rec.get("calls", [])
        m.calls += len(calls)
        stops = [c2["response"]["stop_reason"] for c2 in calls if c2.get("response")]
        m.truncated += int("max_tokens" in stops)
        m.refusals += int("refusal" in stops)
        m.call_errors += int(any(c2.get("error") for c2 in calls))
        m.latencies_s.append(sum(c2.get("latency_s", 0.0) for c2 in calls))
        for c2 in calls:
            r = c2.get("response")
            if r:
                u = r["usage"]
                m.input_tokens += u["input_tokens"]
                m.output_tokens += u["output_tokens"]
                m.cache_read_tokens += u.get("cache_read_input_tokens", 0)
                m.cache_write_tokens += u.get("cache_creation_input_tokens", 0)
            cost, src = _call_cost(c2)
            if cost is None:
                m.unpriced_calls += 1
            else:
                m.cost_usd += cost
                sources[key].add(src)
    for key, m in groups.items():
        if len(sources[key]) == 1:
            m.cost_source = next(iter(sources[key]))
        elif sources[key]:
            m.cost_source = "mixed"
    return sorted(groups.values(), key=lambda m: (m.arm, m.rep))


def _canon(output: object) -> str:
    return json.dumps(output, sort_keys=True, separators=(",", ":"))


def agreement(
    baseline: Iterable[dict], candidate: Iterable[dict], base_rep: int = 0, cand_rep: int = 0
) -> dict:
    """Exact agreement of outputs between two runs, per item_id."""
    b = {r["item_id"]: r for r in baseline if r.get("rep", 0) == base_rep}
    c = {r["item_id"]: r for r in candidate if r.get("rep", 0) == cand_rep}
    both = sorted(set(b) & set(c))
    agree, disagree = [], []
    for item in both:
        bo, co = b[item].get("output"), c[item].get("output")
        if bo is not None and co is not None and _canon(bo) == _canon(co):
            agree.append(item)
        else:
            disagree.append(item)
    return {
        "compared": len(both),
        "agree": len(agree),
        "disagree": len(disagree),
        "disagree_items": disagree,
        "only_baseline": sorted(set(b) - set(c)),
        "only_candidate": sorted(set(c) - set(b)),
    }


def _frac(k: int, n: int) -> str:
    """'k of n (p%)'; exact 0% and 100% only when exact, otherwise one decimal."""
    if not n:
        return "0 of 0"
    pct = 100 * k / n
    shown = f"{pct:.0f}" if k in (0, n) else f"{pct:.1f}"
    return f"{k} of {n} ({shown}%)"


def render_table(metrics: list[ArmMetrics]) -> str:
    cols = [f"{m.arm} r{m.rep}" for m in metrics]
    rows = [
        ("Items", [str(m.n) for m in metrics]),
        ("Parse success", [_frac(m.parsed, m.n) for m in metrics]),
        ("Schema valid", [_frac(m.schema_valid, m.n) for m in metrics]),
        ("Correct vs labels", [_frac(m.correct, m.graded) for m in metrics]),
        ("Truncated (max_tokens)", [str(m.truncated) for m in metrics]),
        ("Refusals", [str(m.refusals) for m in metrics]),
        ("Call errors", [str(m.call_errors) for m in metrics]),
        ("Median latency s", [_fmt(m.summary()["median_latency_s"]) for m in metrics]),
        ("Mean input tokens", [_fmt(m.summary()["mean_input_tokens"], 0) for m in metrics]),
        ("Mean output tokens", [_fmt(m.summary()["mean_output_tokens"], 0) for m in metrics]),
        ("Cost per item USD", [_fmt(m.summary()["cost_per_item_usd"], 6) for m in metrics]),
        ("Cost source", [m.cost_source for m in metrics]),
    ]
    out = ["| Metric | " + " | ".join(cols) + " |", "| --- |" + " --- |" * len(cols)]
    for name, vals in rows:
        out.append(f"| {name} | " + " | ".join(vals) + " |")
    return "\n".join(out) + "\n"


def _fmt(v: float | None, digits: int = 2) -> str:
    return "n/a" if v is None else f"{v:.{digits}f}"


def metrics_dicts(metrics: list[ArmMetrics]) -> list[dict]:
    return [{**asdict(m), "summary": m.summary()} for m in metrics]
