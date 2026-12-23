"""Scan a cloned subject repository and write results/scanner/<date>-<name>-scan.{json,md}.

Offline, no API calls. Usage: uv run python scripts/scan_subject.py <name> <path>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from o2c.provenance import REPO_ROOT, git_commit, utc_date
from o2c.scanner import format_table, scan_path

OUT = REPO_ROOT / "results" / "scanner"


def main(argv: list[str]) -> int:
    name, path = argv[0], Path(argv[1]).resolve()
    result = scan_path(path)
    date = utc_date()
    data = result.to_dict()
    data["root"] = f"<{name} clone>"
    record = {
        "study": "scanner",
        "script": "scripts/scan_subject.py",
        "git_commit": git_commit(),
        "date": date,
        "subject": name,
        "subject_commit": git_commit(path),
        "models": [],
        "provider": "none",
        "cost_usd": 0.0,
        "scan": data,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{date}-{name}-scan.json").write_text(json.dumps(record, indent=2) + "\n")
    table = format_table(result).replace(str(path), f"<{name} clone>")
    md = (
        f"# Scan of {name} at {record['subject_commit']}\n\n"
        f"Date {date}, kit commit {record['git_commit']}. Source: "
        f"`results/scanner/{date}-{name}-scan.json`, produced by `scripts/scan_subject.py`.\n\n"
        f"```\n{table}\n```\n"
    )
    (OUT / f"{name}-scan.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
