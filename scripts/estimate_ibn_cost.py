"""Offline cost estimate for every ibn-llm arm (character-based; see src/o2c/estimate.py).

Writes case-studies/ibn-llm/COST_ESTIMATE.{json,md}. No API calls.
Usage: uv run python scripts/estimate_ibn_cost.py <ibn-llm clone>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from o2c.estimate import estimate_arm
from o2c.provenance import REPO_ROOT, git_commit, utc_date
from o2c.subjects.ibn_llm import ARMS, SHARED_CONFIG, load_items, load_subject_module

OUT = REPO_ROOT / "case-studies" / "ibn-llm"
PLANS = [("pilot", 5, 1, False), ("full", None, 3, False), ("headline", None, 3, True)]


def main(argv: list[str]) -> int:
    clone = Path(argv[0]).resolve()
    kit_commit = git_commit()
    modules = {ref: load_subject_module(clone, ref) for ref in {a.ref for a in ARMS.values()}}
    rows = []
    for plan, limit, reps, headline in PLANS:
        items = load_items(headline_only=headline)[:limit]
        for arm in ARMS.values():
            est = estimate_arm(arm, items, reps, module=modules[arm.ref])
            rows.append({"plan": plan, "shared_with": SHARED_CONFIG.get(arm.arm_id), **est})
    record = {
        "kind": "estimate (character-based, not measured)",
        "script": "scripts/estimate_ibn_cost.py",
        "kit_commit": kit_commit,
        "date": utc_date(),
        "subject_commit": {ref: git_commit_of(clone, ref) for ref in modules},
        "rows": rows,
    }
    (OUT / "COST_ESTIMATE.json").write_text(json.dumps(record, indent=2) + "\n")
    lines = [
        "| Plan | Arm | Model | Calls | max_tokens | Input tok | Output tok low / mid / high |"
        " Cost USD low / mid / high |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        o, c = r["output_tokens"], r["cost_usd"]
        note = f" (= {r['shared_with']})" if r["shared_with"] else ""
        lines.append(
            f"| {r['plan']} | {r['arm']}{note} | {r['model']} | {r['calls']} | {r['max_tokens']} |"
            f" {r['input_tokens']} | {o['low']} / {o['mid']} / {o['high']} |"
            f" {c['low']:.4f} / {c['mid']:.4f} / {c['high']:.4f} |"
        )
    table = "\n".join(lines) + "\n"
    (OUT / "cost-estimate-table.md").write_text(table)
    print(table)
    return 0


def git_commit_of(clone: Path, ref: str) -> str:
    import subprocess

    return subprocess.run(
        ["git", "-C", str(clone), "rev-parse", "--short", ref], capture_output=True, text=True
    ).stdout.strip()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
