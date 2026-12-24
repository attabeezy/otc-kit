"""Summarise a full ibn-llm sweep: headline correctness with counts, excluded items separately,
rep-to-rep spread, output-shape findings, cost; and build the 30-item disagreement review sheet.

Offline. Reads runs/<sweep_id>/*.jsonl (already redacted), copies them to results/ibn-llm/raw/,
writes results/ibn-llm/<date>-sweep.json, results/ibn-llm/sweep.md, and
case-studies/ibn-llm/review/review-sheet.md (outputs to review; verdicts are recorded by hand in
case-studies/ibn-llm/review/verdicts.json).

Usage: uv run python scripts/sweep_report.py <sweep_id>

In a clean clone (no runs/ directory) it reads the committed records instead:
    uv run python scripts/sweep_report.py ibn-sweep-20261223
reads results/ibn-llm/raw/ibn-sweep-20261223-<arm>.jsonl and rewrites the same outputs.
"""

from __future__ import annotations

import json
import random
import shutil
import statistics
import sys
from collections import defaultdict

from o2c.capture import load_records
from o2c.parity import _canon, arm_metrics, metrics_dicts, render_table
from o2c.provenance import REPO_ROOT, git_commit
from o2c.subjects.ibn_llm import ARMS, classify, load_items

OUT = REPO_ROOT / "results" / "ibn-llm"
REVIEW = REPO_ROOT / "case-studies" / "ibn-llm" / "review"
SAMPLE_SEED = 20261223
SAMPLE_SIZE = 30
ORDER = [
    "N1_old_route_haiku45",
    "N2_new_code_haiku45",
    "N3_new_code_haiku55",
    "V1_openai_source",
    "V3_sonnet55_native",
]
PAIRS = [
    ("N1_old_route_haiku45", "N2_new_code_haiku45", "code change (same model)"),
    ("N2_new_code_haiku45", "N3_new_code_haiku55", "model change (same code)"),
    ("V1_openai_source", "N3_new_code_haiku55", "vendor: gpt-4.1-nano to Haiku 5.5"),
    ("V1_openai_source", "V3_sonnet55_native", "vendor: gpt-4.1-nano to Sonnet 5.5"),
]


def text_of(rec: dict) -> str:
    resp = rec["calls"][0].get("response") if rec["calls"] else None
    return resp["text"] if resp else ""


def correct(rec: dict) -> bool:
    return bool((rec.get("grade") or {}).get("correct"))


def correctness(recs: list[dict], ids: set[str]) -> dict:
    by_rep = defaultdict(list)
    for r in recs:
        if r["item_id"] in ids:
            by_rep[r["rep"]].append(correct(r))
    reps = {rep: {"correct": sum(v), "n": len(v)} for rep, v in sorted(by_rep.items())}
    rates = [x["correct"] / x["n"] for x in reps.values() if x["n"]]
    per_item = defaultdict(list)
    for r in recs:
        if r["item_id"] in ids:
            per_item[r["item_id"]].append(correct(r))
    return {
        "per_rep": reps,
        "mean_rate": statistics.mean(rates) if rates else None,
        "min_rate": min(rates) if rates else None,
        "max_rate": max(rates) if rates else None,
        "items_correct_all_reps": sum(all(v) for v in per_item.values()),
        "items_correct_no_rep": sum(not any(v) for v in per_item.values()),
        "items_mixed": sum(any(v) and not all(v) for v in per_item.values()),
        "n_items": len(per_item),
    }


def main(argv: list[str]) -> int:
    sweep = argv[0]
    kit_commit = git_commit()
    run_dir = REPO_ROOT / "runs" / sweep
    from_runs = run_dir.is_dir()

    def path(a: str):
        if from_runs:
            return run_dir / f"{a}.jsonl"
        return OUT / "raw" / f"{sweep}-{a}.jsonl"

    records = {a: load_records(path(a)) for a in ORDER if path(a).exists()}
    if not records:
        print(f"no records for {sweep} in runs/ or results/ibn-llm/raw/", file=sys.stderr)
        return 2
    items = {it["item_id"]: it for it in load_items(headline_only=False)}
    headline = {i for i, it in items.items() if it["headline"]}
    excluded = set(items) - headline
    date = min(r["ts"] for rs in records.values() for r in rs)[:10]

    arms = {}
    for a, recs in records.items():
        m = arm_metrics(recs, classify)
        resp = [
            r["calls"][0]["response"] for r in recs if r["calls"] and r["calls"][0].get("response")
        ]
        arms[a] = {
            "model": ARMS[a].model,
            "provider": ARMS[a].provider,
            "item_runs": len(recs),
            "reps": sorted({r["rep"] for r in recs}),
            "headline": correctness(recs, headline),
            "excluded": correctness(recs, excluded),
            "fenced_json_replies": sum(text_of(r).lstrip().startswith("```") for r in recs),
            "replies_with_thinking": sum("thinking" in x["content_types"] for x in resp),
            "max_output_tokens": max((x["usage"]["output_tokens"] for x in resp), default=0),
            "cost_usd": sum(x.cost_usd for x in m),
            "metrics": metrics_dicts(m),
        }

    rng = random.Random(SAMPLE_SEED)
    sample = sorted(rng.sample(sorted(headline), SAMPLE_SIZE))
    review = []
    for base, cand, what in PAIRS:
        if base not in records or cand not in records:
            continue
        b = {r["item_id"]: r for r in records[base] if r["rep"] == 0}
        c = {r["item_id"]: r for r in records[cand] if r["rep"] == 0}
        diffs = [
            i
            for i in sample
            if i in b and i in c and _canon(b[i].get("output")) != _canon(c[i].get("output"))
        ]
        review.append(
            {
                "baseline": base,
                "candidate": cand,
                "what": what,
                "disagree": diffs,
                "compared": sum(1 for i in sample if i in b and i in c),
            }
        )

    record = {
        "study": "ibn-llm-sweep",
        "script": "scripts/sweep_report.py",
        "runner": "scripts/run_ibn_arm.py",
        "git_commit": kit_commit,
        "date": date,
        "sweep_id": sweep,
        "models": [ARMS[a].model for a in arms],
        "provider": "anthropic+openrouter",
        "n_tasks": {"headline": len(headline), "excluded": len(excluded)},
        "n_runs_per_task": 3,
        "arms": arms,
        "frozen": False,
        "held_out": False,
        "review_sample": {
            "seed": SAMPLE_SEED,
            "size": SAMPLE_SIZE,
            "items": sample,
            "pairs": review,
        },
        "cost_usd": {
            p: sum(v["cost_usd"] for v in arms.values() if v["provider"] == p)
            for p in ("anthropic", "openrouter")
        },
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "raw").mkdir(exist_ok=True)
    for a in records:
        if from_runs:
            shutil.copy(path(a), OUT / "raw" / f"{sweep}-{a}.jsonl")
    (OUT / f"{date}-sweep.json").write_text(json.dumps(record, indent=2) + "\n")

    def frac(x):
        return f"{x['correct']} of {x['n']}"

    lines = [
        f"# ibn-llm parity sweep ({sweep})",
        "",
        f"Date {date}, kit commit {kit_commit}. Source `results/ibn-llm/{date}-sweep.json`, made "
        "by `scripts/sweep_report.py` from records written by `scripts/run_ibn_arm.py`. "
        "Correct means "
        "ibn-llm's semantic evaluator found the output equivalent to the gold rule "
        "(`semantic_equivalence or raw_exact_match`).",
        "",
        f"## Headline: correctness on the {len(headline)} headline items",
        "",
        "| Arm | Rep 0 | Rep 1 | Rep 2 | Mean | Items right in all reps | in no rep | mixed |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for a, v in arms.items():
        h = v["headline"]
        reps = [frac(h["per_rep"][r]) if r in h["per_rep"] else "not run" for r in (0, 1, 2)]
        lines.append(
            f"| {a} | {' | '.join(reps)} | {100 * h['mean_rate']:.1f}% | "
            f"{h['items_correct_all_reps']} | {h['items_correct_no_rep']} | {h['items_mixed']} |"
        )
    lines += [
        "",
        f"## Excluded items ({len(excluded)}: gold fails the parser's schema, or prompt leak)",
        "",
        "| Arm | Rep 0 | Rep 1 | Rep 2 |",
        "| --- | --- | --- | --- |",
    ]
    for a, v in arms.items():
        e = v["excluded"]
        reps = [frac(e["per_rep"][r]) if r in e["per_rep"] else "not run" for r in (0, 1, 2)]
        lines.append(f"| {a} | {' | '.join(reps)} |")
    lines += [
        "",
        "## Output shape",
        "",
        "| Arm | Item runs | Fenced JSON replies | Replies with a thinking block | Max output "
        "tokens |",
        "| --- | --- | --- | --- | --- |",
    ]
    for a, v in arms.items():
        lines.append(
            f"| {a} | {v['item_runs']} | {v['fenced_json_replies']} | "
            f"{v['replies_with_thinking']} | {v['max_output_tokens']} |"
        )
    all_m = []
    for recs in records.values():
        all_m += arm_metrics(recs, classify)
    lines += ["", "## All metrics, per rep (all 202 items, or 178 for V3)", "", render_table(all_m)]
    lines += [
        f"Spend: Anthropic ${record['cost_usd']['anthropic']:.4f}, OpenRouter "
        f"${record['cost_usd']['openrouter']:.4f}.",
        "",
    ]
    md = "\n".join(lines) + "\n"
    (OUT / "sweep.md").write_text(md)

    REVIEW.mkdir(parents=True, exist_ok=True)
    sheet = [
        "# Disagreement review sheet (generated)",
        "",
        f"Sample: {SAMPLE_SIZE} headline items, `random.Random({SAMPLE_SEED}).sample`, rep 0. "
        "Verdicts are in `verdicts.json`.",
        "",
    ]
    for pr in review:
        sheet += [
            f"## {pr['baseline']} vs {pr['candidate']} ({pr['what']}): "
            f"{len(pr['disagree'])} of {pr['compared']} differ",
            "",
        ]
        b = {r["item_id"]: r for r in records[pr["baseline"]] if r["rep"] == 0}
        c = {r["item_id"]: r for r in records[pr["candidate"]] if r["rep"] == 0}
        for i in pr["disagree"]:
            sheet += [
                f"### {i} ({items[i]['controller']})",
                "",
                f"Intent: {items[i]['intent']}",
                "",
                f"- gold: `{json.dumps(items[i]['expected'], sort_keys=True)}`",
                f"- {pr['baseline']} (correct={correct(b[i])}): "
                f"`{json.dumps(b[i].get('output'), sort_keys=True)}`",
                f"- {pr['candidate']} (correct={correct(c[i])}): "
                f"`{json.dumps(c[i].get('output'), sort_keys=True)}`",
                "",
            ]
    (REVIEW / "review-sheet.md").write_text("\n".join(sheet) + "\n")
    print(md)
    for pr in review:
        print(pr["baseline"], pr["candidate"], len(pr["disagree"]), "of", pr["compared"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
