"""Spend per provider and per experiment, from ledger.csv. Offline.

Usage: uv run python scripts/spend_summary.py
"""

from __future__ import annotations

from collections import defaultdict

from o2c.ledger import CAPS, read_rows


def experiment(note: str) -> str:
    if note.startswith("unaided"):
        return "unaided baseline"
    if "pilot" in note:
        return "pilot"
    return note.split()[0] if note else "other"


def main() -> int:
    by = defaultdict(float)
    total = defaultdict(float)
    for r in read_rows():
        cost = float(r["cost_usd"])
        by[(r["provider"], experiment(r["note"]))] += cost
        total[r["provider"]] += cost
    for provider in sorted(total):
        parts = ", ".join(f"{exp} ${v:.4f}" for (p, exp), v in sorted(by.items()) if p == provider)
        print(f"{provider}: ${total[provider]:.4f} of ${CAPS[provider]:.2f} ({parts})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
