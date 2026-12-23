"""Compare scanner output with hand-written labels (tests/fixtures/scanner/*.expected.json)."""

from __future__ import annotations

import json
from pathlib import Path

from o2c.scanner import scan_path


def _key(site: dict) -> tuple[int, str]:
    return site["line"], site["api"]


def evaluate_fixture(py_path: Path, label_path: Path) -> dict:
    label = json.loads(label_path.read_text(encoding="utf-8"))
    result = scan_path(py_path)
    got = {
        (c.line, c.api): {
            "line": c.line,
            "api": c.api,
            "model": c.model,
            "stream": c.stream,
            "async": c.is_async,
            "fields": c.fields,
        }
        for c in result.call_sites
    }
    exp = {_key(s): s for s in label["call_sites"]}
    found = sorted(set(got) & set(exp))
    missed = sorted(set(exp) - set(got))
    false_pos = sorted(set(got) - set(exp))

    attr = {"model": 0, "stream": 0, "async": 0}
    fields_tp = fields_exp = fields_got = 0
    for k in found:
        e, g = exp[k], got[k]
        for a in attr:
            attr[a] += int(e[a] == g[a])
        ef, gf = set(e["fields"]), set(g["fields"])
        fields_tp += len(ef & gf)
        fields_exp += len(ef)
        fields_got += len(gf)

    got_clients = {(c.line, c.provider) for c in result.clients}
    exp_clients = {(c["line"], c["provider"]) for c in label["clients"]}
    got_wrappers = {w.name for w in result.wrappers}
    exp_wrappers = set(label.get("wrappers", []))
    return {
        "fixture": py_path.name,
        "expected": len(exp),
        "found": len(found),
        "missed": [list(k) for k in missed],
        "false_positives": [list(k) for k in false_pos],
        "attr_correct": attr,
        "fields": {"tp": fields_tp, "expected": fields_exp, "reported": fields_got},
        "clients": {
            "expected": len(exp_clients),
            "found": len(got_clients & exp_clients),
            "false_positives": len(got_clients - exp_clients),
        },
        "wrappers": {
            "expected": len(exp_wrappers),
            "found": len(got_wrappers & exp_wrappers),
            "false_positives": len(got_wrappers - exp_wrappers),
        },
    }


def evaluate_dir(fixture_dir: Path) -> dict:
    rows = []
    for label_path in sorted(fixture_dir.glob("*.expected.json")):
        py_path = label_path.with_name(label_path.name.replace(".expected.json", ".py"))
        rows.append(evaluate_fixture(py_path, label_path))
    return {"rows": rows, "summary": summarize(rows)}


def summarize(rows: list[dict]) -> dict:
    exp = sum(r["expected"] for r in rows)
    found = sum(r["found"] for r in rows)
    missed = sum(len(r["missed"]) for r in rows)
    fp = sum(len(r["false_positives"]) for r in rows)
    attr = {a: sum(r["attr_correct"][a] for r in rows) for a in ("model", "stream", "async")}
    ftp = sum(r["fields"]["tp"] for r in rows)
    fexp = sum(r["fields"]["expected"] for r in rows)
    fgot = sum(r["fields"]["reported"] for r in rows)

    def block(key: str) -> dict:
        return {
            "expected": sum(r[key]["expected"] for r in rows),
            "found": sum(r[key]["found"] for r in rows),
            "false_positives": sum(r[key]["false_positives"] for r in rows),
        }

    return {
        "fixtures": len(rows),
        "call_sites_expected": exp,
        "call_sites_found": found,
        "call_sites_missed": missed,
        "call_sites_false_positives": fp,
        "attributes_correct_on_found": attr,
        "fields_true_positive": ftp,
        "fields_expected_on_found": fexp,
        "fields_reported_on_found": fgot,
        "clients": block("clients"),
        "wrappers": block("wrappers"),
    }


def render_markdown(summary: dict, rows: list[dict], header: str) -> str:
    s = summary
    n = s["call_sites_found"]
    ok = s["attributes_correct_on_found"]

    def frac(a: int, b: int) -> str:
        return f"{a} of {b} ({100 * a / b:.0f}%)" if b else "0 of 0"

    lines = [
        header,
        "",
        "| Measure | Result |",
        "| --- | --- |",
        f"| Call sites found (recall) | {frac(s['call_sites_found'], s['call_sites_expected'])} |",
        f"| Call sites missed | {s['call_sites_missed']} |",
        f"| False positives | {s['call_sites_false_positives']} |",
        f"| Model value correct, on found sites | {frac(ok['model'], n)} |",
        f"| Stream flag correct, on found sites | {frac(ok['stream'], n)} |",
        f"| Async flag correct, on found sites | {frac(ok['async'], n)} |",
        "| Response fields recall, on found sites | "
        f"{frac(s['fields_true_positive'], s['fields_expected_on_found'])} |",
        "| Response fields precision, on found sites | "
        f"{frac(s['fields_true_positive'], s['fields_reported_on_found'])} |",
        f"| Client constructions found | {frac(s['clients']['found'], s['clients']['expected'])} |",
        f"| Client false positives | {s['clients']['false_positives']} |",
        f"| Wrapper functions found | {frac(s['wrappers']['found'], s['wrappers']['expected'])} |",
        f"| Wrapper false positives | {s['wrappers']['false_positives']} |",
        "",
        "Per fixture misses and false positives:",
        "",
    ]
    bad = [r for r in rows if r["missed"] or r["false_positives"]]
    if not bad:
        lines.append("- none")
    for r in bad:
        fp = r["false_positives"]
        lines.append(f"- {r['fixture']}: missed {r['missed']}, false positives {fp}")
    return "\n".join(lines) + "\n"
