"""Command line entry point."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

DESCRIPTION = "Switch providers with evidence, not hope."


def _cmd_scan(args: argparse.Namespace) -> int:
    from o2c.scanner import format_table, scan_path

    result = scan_path(args.path)
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(result.to_dict(), indent=2) + "\n")
    print(format_table(result))
    return 0


def _cmd_demo() -> int:
    """Offline, from saved data: scan, plan and diff one fixture; score the scanner; show the
    ibn-llm sweep results recomputed from the saved records."""
    import difflib

    from o2c.capture import load_records
    from o2c.provenance import REPO_ROOT
    from o2c.rules import apply_source, plan_source
    from o2c.scanner import format_table, scan_path
    from o2c.scanner_eval import evaluate_dir, render_markdown

    fixtures = REPO_ROOT / "tests" / "fixtures" / "scanner"
    f07 = fixtures / "f07_openrouter_base_url.py"
    print("== 1. Scan one fixture (an OpenRouter call)\n")
    one = scan_path(f07)
    one.root = "tests/fixtures/scanner/f07_openrouter_base_url.py"
    print(format_table(one))
    print("\n== 2. Rules: actions and the auto edits as a diff\n")
    src = f07.read_text()
    plan = plan_source(src, f07.name)
    for a in plan.all_actions():
        print(f"  {a.kind:6} {a.target:28} {a.change}")
    out = apply_source(src, plan)
    print(
        "".join(
            difflib.unified_diff(
                src.splitlines(True),
                out.splitlines(True),
                f07.name,
                f07.name + " (rules applied)",
                n=1,
            )
        )
    )
    print("== 3. Scanner vs hand-written labels\n")
    ev = evaluate_dir(fixtures)
    print(
        render_markdown(ev["summary"], ev["rows"], "Scanner vs labels on the hand-written fixtures")
    )
    sweep = REPO_ROOT / "results" / "ibn-llm" / "2026-12-23-sweep.json"
    if not sweep.exists():
        print("(ibn-llm sweep results not found; skipped)")
        return 0
    print("== 4. ibn-llm parity sweep, recomputed from the saved records (no network)\n")
    data = json.loads(sweep.read_text())
    items = {}
    for line in (REPO_ROOT / "case-studies" / "ibn-llm" / "inputs" / "intents.jsonl").open():
        it = json.loads(line)
        items[it["item_id"]] = it["headline"]
    print("| Arm | Model | Item runs | Headline correct (3 reps) | Fenced JSON replies |")
    print("| --- | --- | --- | --- | --- |")
    for arm, meta in data["arms"].items():
        recs = load_records(
            REPO_ROOT / "results" / "ibn-llm" / "raw" / f"{data['sweep_id']}-{arm}.jsonl"
        )
        head = [r for r in recs if items[r["item_id"]]]
        ok = sum(bool((r.get("grade") or {}).get("correct")) for r in head)
        fenced = sum(
            bool(r["calls"]) and r["calls"][0]["response"]["text"].lstrip().startswith("```")
            for r in recs
        )
        print(
            f"| {arm} | {meta['model']} | {len(recs)} | {ok} of {len(head)} "
            f"({100 * ok / len(head):.1f}%) | {fenced} |"
        )
    print("\nFull results: case-studies/ibn-llm/RESULTS.md")
    return 0


def _cmd_plan(args: argparse.Namespace) -> int:
    import subprocess

    from o2c.report import render_migration
    from o2c.rules import apply_source, plan_path

    root = Path(args.path)
    plans = plan_path(root, args.target_model, require_tests=not args.no_test_check)
    notes = Path(args.notes).read_text() if args.notes else None
    md = render_migration(plans, args.title, args.label or str(root), args.target_model, notes)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(md)
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps([fp.to_dict() for fp in plans], indent=2) + "\n")
    print(md)
    if args.apply:
        if not root.is_dir():
            print("--apply needs a directory inside a git work tree")
            return 2
        branch = subprocess.run(
            ["git", "-C", str(root), "branch", "--show-current"],
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
        if branch in ("", "main", "master"):
            print(f"refusing to apply on branch {branch or '<none>'}; create a branch first")
            return 2
        for fp in plans:
            if not fp.appliable:
                print(f"skipped {fp.file}: a stop item, or a client the rules cannot convert")
                continue
            open_items = sum(a.kind == "assist" for a in fp.all_actions())
            if open_items and not args.allow_partial:
                print(
                    f"skipped {fp.file}: {open_items} assist items open (see MIGRATION.md; "
                    "--allow-partial writes the auto edits anyway)"
                )
                continue
            path = root / fp.file
            src = path.read_text(encoding="utf-8")
            out = apply_source(src, fp, allow_partial=args.allow_partial)
            if out != src:
                path.write_text(out, encoding="utf-8")
                note = (
                    f"; {open_items} assist items remain, the file will not run until they are done"
                    if open_items
                    else ""
                )
                print(f"applied auto edits to {fp.file}{note}")
    return 0


def _cmd_results(args: argparse.Namespace) -> int:
    from o2c.capture import load_records
    from o2c.report import render_results

    run_dir = Path(args.run_dir)
    pre = args.strip_prefix or ""
    records = {
        p.stem.removeprefix(pre): load_records(p) for p in sorted(run_dir.glob(f"{pre}*.jsonl"))
    }
    pairs = [tuple(p.split(":", 1)) for p in args.pair]
    classify = None
    if args.subject == "ibn-llm":
        from o2c.subjects.ibn_llm import classify
    kwargs = {"classify": classify} if classify else {}
    intro = Path(args.intro_file).read_text().strip() if args.intro_file else args.intro
    md = render_results(records, args.title, intro, pairs, **kwargs)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(md)
    print(md)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="o2c", description=DESCRIPTION)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("demo", help="Run the offline demo from saved data (no API key).")
    p_scan = sub.add_parser("scan", help="Find OpenAI-style model calls in a Python tree.")
    p_scan.add_argument("path")
    p_scan.add_argument("--json", help="Write the full scan result as JSON to this path.")
    p_plan = sub.add_parser("plan", help="Plan the migration of a Python tree (MIGRATION.md).")
    p_plan.add_argument("path")
    p_plan.add_argument("--target-model", default=None, help="Claude model for non-Claude models")
    p_plan.add_argument("--title", default="Migration plan")
    p_plan.add_argument("--label", default=None, help="How to name the source in the report")
    p_plan.add_argument("--out", help="Write MIGRATION.md here")
    p_plan.add_argument("--notes", help="Markdown file appended as a Notes section")
    p_plan.add_argument("--json", help="Write the plan as JSON here")
    p_plan.add_argument(
        "--no-test-check",
        action="store_true",
        help="Do not stop on call sites that no test mentions",
    )
    p_plan.add_argument(
        "--apply", action="store_true", help="Apply auto edits in place (refuses on main/master)"
    )
    p_plan.add_argument(
        "--allow-partial",
        action="store_true",
        help="With --apply, also write files that still have assist items (they will not run)",
    )
    p_res = sub.add_parser("results", help="Write RESULTS.md from a directory of run records.")
    p_res.add_argument("run_dir")
    p_res.add_argument("--pair", action="append", default=[], help="BASELINE:CANDIDATE arms")
    p_res.add_argument("--title", default="Results")
    p_res.add_argument("--intro", default="")
    p_res.add_argument("--intro-file", default=None, help="Markdown file used as the intro")
    p_res.add_argument("--subject", choices=["ibn-llm"], default=None)
    p_res.add_argument(
        "--strip-prefix", default=None, help="Read only <prefix>*.jsonl and drop the prefix"
    )
    p_res.add_argument("--out", help="Write RESULTS.md here")
    args = parser.parse_args(argv)
    if args.command == "plan":
        return _cmd_plan(args)
    if args.command == "results":
        return _cmd_results(args)
    if args.command == "demo":
        return _cmd_demo()
    if args.command == "scan":
        return _cmd_scan(args)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
