"""Measure scanner accuracy on the hand-written fixtures and write results/scanner/.

Offline, no API calls. Usage: uv run python scripts/scanner_accuracy.py
"""

from __future__ import annotations

import json

from o2c.provenance import REPO_ROOT, git_commit, utc_date
from o2c.scanner_eval import evaluate_dir, render_markdown

FIXTURES = REPO_ROOT / "tests" / "fixtures" / "scanner"
OUT = REPO_ROOT / "results" / "scanner"


def main() -> int:
    ev = evaluate_dir(FIXTURES)
    date = utc_date()
    record = {
        "study": "scanner",
        "script": "scripts/scanner_accuracy.py",
        "git_commit": git_commit(),
        "date": date,
        "models": [],
        "provider": "none",
        "n_tasks": len(ev["rows"]),
        "n_runs_per_task": 1,
        "arms": ["scanner"],
        "frozen": False,
        "held_out": False,
        "cost_usd": 0.0,
        "note": "Inputs are 34 hand-written fixture files under tests/fixtures/scanner/. f01-f30 "
        "were labelled by hand before the scanner was written, by the scanner's author. f31-f34 "
        "come from an independent reviewer's probes, labelled before the scanner was changed.",
        "rows": ev["rows"],
        "summary": ev["summary"],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{date}-fixture-accuracy.json").write_text(json.dumps(record, indent=2) + "\n")
    header = (
        f"# Scanner accuracy on hand-written fixtures\n\n"
        f"Date {date}, commit {record['git_commit']}, {record['n_tasks']} fixture files "
        "(tests/fixtures/scanner/, hand-written; f01-f30 labelled before the scanner existed, "
        "f31-f34 from reviewer probes, labelled before the scanner was changed for them). "
        f"Source: `results/scanner/{date}-fixture-accuracy.json`, produced by "
        "`scripts/scanner_accuracy.py`."
    )
    md = render_markdown(ev["summary"], ev["rows"], header)
    (OUT / "fixture-accuracy.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
