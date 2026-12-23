"""Summarise a live ibn-llm pilot sweep and project full-sweep costs from measured usage.

Reads runs/<sweep_id>/*.jsonl (already redacted), copies them to results/ibn-llm/raw/, and writes
results/ibn-llm/<date>-pilot.json and results/ibn-llm/pilot.md. Offline (no API calls).

Usage: uv run python scripts/pilot_report.py <sweep_id>
"""

from __future__ import annotations

import json
import shutil
import sys

from o2c.capture import load_records
from o2c.parity import agreement, arm_metrics, metrics_dicts, render_table
from o2c.provenance import REPO_ROOT, git_commit
from o2c.subjects.ibn_llm import ARMS, classify

OUT = REPO_ROOT / "results" / "ibn-llm"
PLANS = {"full_202x3": 606, "headline_178x1": 178, "sample_30x3": 90, "headline_178x3": 534}
ORDER = [
    "N1_old_route_haiku45",
    "N2_new_code_haiku45",
    "N3_new_code_haiku55",
    "V1_openai_source",
    "V3_sonnet55_native",
]


def fenced(rec: dict) -> bool:
    resp = rec["calls"][0].get("response") if rec["calls"] else None
    return bool(resp and resp["text"].lstrip().startswith("```"))


def main(argv: list[str]) -> int:
    sweep = argv[0]
    kit_commit = git_commit()
    src = REPO_ROOT / "runs" / sweep
    records = {a: load_records(src / f"{a}.jsonl") for a in ORDER if (src / f"{a}.jsonl").exists()}
    metrics = {a: arm_metrics(r, classify)[0] for a, r in records.items()}
    date = min(r["ts"] for rs in records.values() for r in rs)[:10]

    rows, proj = [], []
    for a, m in metrics.items():
        recs = records[a]
        costs = [arm_metrics([r], classify)[0].cost_usd for r in recs]
        mean, worst = m.cost_usd / m.n, max(costs)
        rows.append(
            {
                "arm": a,
                "model": ARMS[a].model,
                "provider": ARMS[a].provider,
                "fenced_json_replies": sum(fenced(r) for r in recs),
                "thinking_blocks": sum(
                    "thinking" in r["calls"][0]["response"]["content_types"] for r in recs
                ),
                "correct_items": [r["item_id"] for r in recs if (r["grade"] or {}).get("correct")],
                "per_item_cost_usd": costs,
                "max_output_tokens": max(
                    r["calls"][0]["response"]["usage"]["output_tokens"] for r in recs
                ),
            }
        )
        proj.append(
            {
                "arm": a,
                "provider": ARMS[a].provider,
                "mean_cost_per_call_usd": mean,
                "max_cost_per_call_usd": worst,
                "plans": {p: {"mean": mean * n, "at_max": worst * n} for p, n in PLANS.items()},
            }
        )

    agree = {}
    if "N1_old_route_haiku45" in records and "N2_new_code_haiku45" in records:
        agree["N1_vs_N2"] = agreement(
            records["N1_old_route_haiku45"], records["N2_new_code_haiku45"]
        )
    if "N2_new_code_haiku45" in records and "N3_new_code_haiku55" in records:
        agree["N2_vs_N3"] = agreement(
            records["N2_new_code_haiku45"], records["N3_new_code_haiku55"]
        )
    if "V1_openai_source" in records and "V3_sonnet55_native" in records:
        agree["V1_vs_V3"] = agreement(records["V1_openai_source"], records["V3_sonnet55_native"])

    total = {"anthropic": 0.0, "openrouter": 0.0}
    for a, m in metrics.items():
        total[ARMS[a].provider] += m.cost_usd
    item_ids = [r["item_id"] for r in next(iter(records.values()))]
    record = {
        "study": "ibn-llm-pilot",
        "script": "scripts/pilot_report.py",
        "runner": "scripts/run_ibn_arm.py",
        "git_commit": kit_commit,
        "date": date,
        "sweep_id": sweep,
        "models": [ARMS[a].model for a in metrics],
        "provider": "anthropic+openrouter",
        "n_tasks": len(item_ids),
        "item_ids": item_ids,
        "n_runs_per_task": 1,
        "arms": list(metrics),
        "frozen": False,
        "held_out": False,
        "cost_usd": total,
        "rows": [*metrics_dicts(list(metrics.values()))],
        "details": rows,
        "agreement": agree,
        "projections": proj,
        "summary": {
            a: {
                "parsed": m.parsed,
                "correct": m.correct,
                "n": m.n,
                "truncated": m.truncated,
                "refusals": m.refusals,
            }
            for a, m in metrics.items()
        },
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "raw").mkdir(exist_ok=True)
    for a in records:
        shutil.copy(src / f"{a}.jsonl", OUT / "raw" / f"{sweep}-{a}.jsonl")
    (OUT / f"{date}-pilot.json").write_text(json.dumps(record, indent=2) + "\n")

    lines = [
        f"# ibn-llm live pilot ({sweep})",
        "",
        f"Date {date}, kit commit {kit_commit}. {len(item_ids)} headline items "
        f"({', '.join(item_ids)}), 1 run per arm. Spend: Anthropic ${total['anthropic']:.4f}, "
        f"OpenRouter ${total['openrouter']:.4f}. Source: `results/ibn-llm/{date}-pilot.json`, "
        "produced by `scripts/pilot_report.py` from records written by `scripts/run_ibn_arm.py`.",
        "",
        "Five items is a pilot for cost and failure modes, not a quality comparison.",
        "",
        render_table(list(metrics.values())),
        "| Arm | Fenced JSON replies | Replies with a thinking block | Max output tokens |",
        "| --- | --- | --- | --- |",
    ]
    for r in rows:
        lines.append(
            f"| {r['arm']} | {r['fenced_json_replies']} of 5 | {r['thinking_blocks']} of 5 |"
            f" {r['max_output_tokens']} |"
        )
    lines += ["", "Agreement of parsed outputs (exact):", ""]
    for k, v in agree.items():
        lines.append(f"- {k}: {v['agree']} of {v['compared']}; differ on {v['disagree_items']}")
    lines += [
        "",
        "Projected cost from measured usage (mean cost per call x calls; 'at max' uses the most "
        "expensive pilot call):",
        "",
        "| Arm | Provider | " + " | ".join(PLANS) + " |",
        "| --- | --- |" + " --- |" * len(PLANS),
    ]
    for p in proj:
        cells = [f"${v['mean']:.3f} (max ${v['at_max']:.3f})" for v in p["plans"].values()]
        lines.append(f"| {p['arm']} | {p['provider']} | " + " | ".join(cells) + " |")
    md = "\n".join(lines) + "\n"
    (OUT / "pilot.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
