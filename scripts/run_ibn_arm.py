"""Run one ibn-llm arm over the labelled intent set and write capture records.

Offline replay (default; no key, no network):
    uv run python scripts/run_ibn_arm.py --arm N2_new_code_haiku45 --clone <ibn-llm clone> \
        --replay runs/<sweep>/N2_new_code_haiku45.jsonl

Live (costs money; only after approval):
    uv run python scripts/run_ibn_arm.py --arm N1_old_route_haiku45 --clone <clone> --limit 5 --live

Live mode loads .env here (never at import), checks the ledger cap against the cost estimate
before the first call, and appends one ledger row after the batch even if it fails part way.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from o2c.capture import JsonlSink, load_records
from o2c.estimate import estimate_arm
from o2c.ledger import COST_SOURCES, CapExceeded, Row, append_row, check_cap
from o2c.parity import arm_metrics, render_table
from o2c.provenance import REPO_ROOT, utc_now
from o2c.subjects.ibn_llm import (
    ARMS,
    classify,
    live_factory,
    load_grader,
    load_items,
    load_subject_module,
    replay_factory,
    run_arm,
)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--arm", required=True, choices=sorted(ARMS))
    p.add_argument("--clone", required=True, type=Path)
    p.add_argument(
        "--code-repo",
        type=Path,
        default=None,
        help="repo to take intent_parser.py from at the arm's ref (default: --clone); "
        "the grader always comes from --clone",
    )
    p.add_argument("--reps", type=int, default=1)
    p.add_argument("--limit", type=int, default=None, help="first N items (pilot)")
    p.add_argument("--headline-only", action="store_true")
    p.add_argument("--item-ids", default=None, help="comma-separated item IDs (overrides --limit)")
    p.add_argument("--sweep-id", default=None)
    p.add_argument("--out", type=Path, default=None)
    p.add_argument(
        "--planned-usd",
        type=float,
        default=None,
        help="planned cost from a measured pilot; default is the offline upper bound",
    )
    p.add_argument("--stop-usd", type=float, default=None, help="hard stop for this run")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--replay", type=Path, help="serve responses from these records")
    mode.add_argument("--live", action="store_true", help="real API calls (costs money)")
    args = p.parse_args(argv)

    if not (args.clone / ".git").exists():
        p.error(f"--clone {args.clone} is not a git clone of ibn-llm")
    arm = ARMS[args.arm]
    items = load_items(headline_only=args.headline_only)
    if args.item_ids:
        wanted = args.item_ids.split(",")
        by_id = {it["item_id"]: it for it in items}
        missing = [i for i in wanted if i not in by_id]
        if missing:
            p.error(f"unknown or excluded item IDs: {missing}")
        items = [by_id[i] for i in wanted]
    else:
        items = items[: args.limit]
    sweep = args.sweep_id or f"ibn-{utc_now():%Y%m%d-%H%M%S}"
    out = args.out or REPO_ROOT / "runs" / sweep / f"{arm.arm_id}.jsonl"
    module = load_subject_module(args.code_repo or args.clone, arm.ref)
    grade = load_grader(args.clone)

    if args.replay:
        records = [r for r in load_records(args.replay) if r["arm"] == arm.arm_id]
        factory = replay_factory(arm, records)
        if arm.code == "old":
            os.environ.setdefault("OPENROUTER_API_KEY", "replay-no-network")
    else:
        from dotenv import load_dotenv

        load_dotenv(REPO_ROOT / ".env")
        key = "OPENROUTER_API_KEY" if arm.provider == "openrouter" else "ANTHROPIC_API_KEY"
        if not os.environ.get(key):
            print(f"{key} is not set; refusing to run live.", file=sys.stderr)
            return 2
        est = args.planned_usd
        if est is None:
            est = estimate_arm(arm, items, args.reps, module=module)["cost_usd"]["high"]
        try:
            check_cap(arm.provider, arm.model, est)
        except CapExceeded as e:
            print(f"Refusing to run: {e}", file=sys.stderr)
            return 3
        factory = live_factory(arm, module)

    sink = JsonlSink(out)
    try:
        n = run_arm(
            arm, module, items, args.reps, sweep, sink, grade, factory, stop_usd=args.stop_usd
        )
    finally:
        if args.live and out.exists():
            recs = [r for r in load_records(out) if r["sweep_id"] == sweep]
            m = arm_metrics(recs, classify)
            src = m[0].cost_source if m else "api_usage_x_price"
            append_row(
                Row(
                    script="scripts/run_ibn_arm.py",
                    provider=arm.provider,
                    model=arm.model,
                    calls=sum(x.calls for x in m),
                    input_tokens=sum(x.input_tokens for x in m),
                    output_tokens=sum(x.output_tokens for x in m),
                    cache_read_tokens=sum(x.cache_read_tokens for x in m),
                    cache_write_tokens=sum(x.cache_write_tokens for x in m),
                    cost_usd=sum(x.cost_usd for x in m),
                    cost_source=src if src in COST_SOURCES else "api_usage_x_price",
                    note=f"{sweep} {arm.arm_id}",
                )
            )
    recs = [r for r in load_records(out) if r["sweep_id"] == sweep]
    print(f"{n} item runs written to {out}")
    print(render_table(arm_metrics(recs, classify)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
