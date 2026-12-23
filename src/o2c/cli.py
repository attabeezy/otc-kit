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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="o2c", description=DESCRIPTION)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("demo", help="Run the offline demo from saved data (no API key).")
    p_scan = sub.add_parser("scan", help="Find OpenAI-style model calls in a Python tree.")
    p_scan.add_argument("path")
    p_scan.add_argument("--json", help="Write the full scan result as JSON to this path.")
    args = parser.parse_args(argv)
    if args.command == "demo":
        print("demo: not built yet")
        return 0
    if args.command == "scan":
        return _cmd_scan(args)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
