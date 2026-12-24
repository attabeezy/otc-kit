"""Run metadata for result files: commit, date and similar provenance fields."""

from __future__ import annotations

import subprocess
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def git_commit(repo: Path = REPO_ROOT) -> str:
    try:
        sha = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=repo, capture_output=True, text=True
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain"], cwd=repo, capture_output=True, text=True
        ).stdout.strip()
    except OSError:
        return "unknown"
    return f"{sha}-dirty" if dirty else (sha or "unknown")


def utc_now() -> datetime:
    return datetime.now(UTC)


def utc_date() -> str:
    return utc_now().strftime("%Y-%m-%d")
