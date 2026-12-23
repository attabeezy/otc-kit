"""Build the labelled ibn-llm intent set from the clone's IBNBench Intent2Flow files.

Offline. Reads data/ibnbench/Intent2Flow-<controller>.csv from an ibn-llm checkout, checks each gold
label against the subject's own schema check and semantic evaluator, flags prompt leakage against
the parser's few-shot examples, and writes case-studies/ibn-llm/inputs/.

Usage: uv run python scripts/build_ibn_inputs.py <ibn-llm clone>
"""

from __future__ import annotations

import ast
import csv
import hashlib
import json
import sys
import types
from pathlib import Path

from o2c.provenance import REPO_ROOT, git_commit, utc_date

CONTROLLERS = ["Ryu", "ONOS", "ODL", "Floodlight"]
OUT = REPO_ROOT / "case-studies" / "ibn-llm" / "inputs"
UPSTREAM = {
    "repository": "https://github.com/Muhammadkamrul/NetIntent",
    "revision": "5d5a2377673893dc8a6585346e64272da43a54fc",
    "directory": "GitHub NetIntent/Datasets",
    "licence": "MIT, Copyright (c) 2025 Muhammadkamrul",
}


def few_shot_examples(parser_src: Path) -> dict:
    tree = ast.parse(parser_src.read_text(encoding="utf-8"))
    for node in tree.body:
        target = node.target if isinstance(node, ast.AnnAssign) else None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
        if isinstance(target, ast.Name) and target.id == "FEW_SHOT_EXAMPLES":
            return ast.literal_eval(node.value)
    raise RuntimeError("FEW_SHOT_EXAMPLES not found")


def canon(obj: object) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def main(argv: list[str]) -> int:
    clone = Path(argv[0]).resolve()
    kit_commit = git_commit()  # before any output is written, so the tree state is the input's
    src = clone / "src"
    # Import the subject's own checks without its import-time load_dotenv().
    sys.modules.setdefault("dotenv", types.SimpleNamespace(load_dotenv=lambda *a, **k: None))
    sys.path.insert(0, str(src))
    from parser.intent_parser import FLOW_SCHEMAS, _validate_schema
    from parser.semantic_evaluator import evaluate_translation_semantics

    shots = few_shot_examples(src / "parser" / "intent_parser.py")
    items, files = [], []
    for c in CONTROLLERS:
        path = clone / "data" / "ibnbench" / f"Intent2Flow-{c}.csv"
        raw = path.read_bytes()
        files.append(
            {
                "file": f"data/ibnbench/{path.name}",
                "sha256": hashlib.sha256(raw).hexdigest(),
                "sha256_lf_no_bom": hashlib.sha256(
                    raw.replace(b"\r\n", b"\n").removeprefix(b"\xef\xbb\xbf")
                ).hexdigest(),
            }
        )
        shot_text = {e["intent"].strip() for e in shots.get(c, [])}
        shot_flow = {canon(e["flow"]) for e in shots.get(c, [])}
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        for i, row in enumerate(rows):
            instruction = row["instruction"].strip()
            gold = json.loads(row["output"])
            try:
                _validate_schema(gold, FLOW_SCHEMAS[c])
                schema_ok, schema_err = True, None
            except ValueError as e:
                schema_ok, schema_err = False, str(e)
            self_eval = evaluate_translation_semantics(gold, gold, c)
            if instruction in shot_text:
                leak = "verbatim_intent"
            elif canon(gold) in shot_flow:
                leak = "same_gold_output"
            else:
                leak = None
            items.append(
                {
                    "item_id": f"{c.lower()}-{i:03d}",
                    "controller": c,
                    "source_row": i,
                    "intent": instruction,
                    "expected": gold,
                    "gold_passes_parser_schema": schema_ok,
                    "gold_schema_error": schema_err,
                    "gold_semantically_canonical": self_eval.semantic_equivalence,
                    "prompt_leak": leak,
                    "headline": schema_ok and leak is None,
                }
            )
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "intents.jsonl").open("w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    counts = {
        "items": len(items),
        "by_controller": {c: sum(it["controller"] == c for it in items) for c in CONTROLLERS},
        "gold_fails_parser_schema": sum(not it["gold_passes_parser_schema"] for it in items),
        "gold_not_semantically_canonical": sum(
            not it["gold_semantically_canonical"] for it in items
        ),
        "prompt_leak_verbatim_intent": sum(it["prompt_leak"] == "verbatim_intent" for it in items),
        "prompt_leak_same_gold_output": sum(
            it["prompt_leak"] == "same_gold_output" for it in items
        ),
        "headline_items": sum(it["headline"] for it in items),
    }
    manifest = {
        "script": "scripts/build_ibn_inputs.py",
        "kit_commit": kit_commit,
        "date": utc_date(),
        "subject": "ibn-llm",
        "subject_commit": git_commit(clone),
        "upstream": UPSTREAM,
        "files": files,
        "counts": counts,
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(counts, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
