# ibn-llm intent set: provenance, licence and labels

`intents.jsonl`: 202 labelled intents, one JSON object per line. Built by
`scripts/build_ibn_inputs.py` from the ibn-llm clone at `f425ea5`; counts and file hashes in
`manifest.json`.

## Source and licence

- Files: `data/ibnbench/Intent2Flow-{Ryu,ONOS,ODL,Floodlight}.csv` in ibn-llm. ibn-llm tracks them in
  git since `f425ea5`.
- Upstream: IBNBench, from the NetIntent repository <https://github.com/Muhammadkamrul/NetIntent>,
  directory `GitHub NetIntent/Datasets`, revision `5d5a2377673893dc8a6585346e64272da43a54fc` (the
  same revision ibn-llm pins for its FlowConflict files in `docs/REPRODUCE.md`; it is also the head of
  `main` on 2026-12-23).
- Check done on 2026-12-23: downloaded the four upstream Intent2Flow CSVs at that revision and
  compared them with the ibn-llm copies. Contents are identical after normalising line endings
  (upstream uses CRLF for three files) and the UTF-8 BOM. Both hashes are in `manifest.json`.
- Licence: MIT, Copyright (c) 2025 Muhammadkamrul. Full text in `LICENSE-NetIntent`. The rows are
  reproduced here with that notice.
- Reference: M. K. Hossain and W. Aljoby, "NetIntent: Leveraging Large Language Models for End-to-End
  Intent-Based SDN Automation", 2025.

## Fields

| Field | Meaning |
| --- | --- |
| item_id | `<controller>-<row>` with the 0-based CSV row |
| controller | Ryu, ONOS, ODL or Floodlight (the `controller` argument of `translate_intent`) |
| intent | The `instruction` column, stripped |
| expected | The `output` column, parsed JSON: the gold flow rule |
| gold_passes_parser_schema | Whether the gold rule passes ibn-llm's own `FLOW_SCHEMAS` check in `translate_intent` |
| gold_semantically_canonical | Whether ibn-llm's `evaluate_translation_semantics(gold, gold)` reports semantic equivalence |
| prompt_leak | `verbatim_intent` if the intent appears in the parser's few-shot examples, `same_gold_output` if the gold rule equals a few-shot example output, else null |
| headline | `gold_passes_parser_schema` and no prompt leak |

## Are the labels usable as-is?

Yes, with the scoring rule below. Exact match against the gold JSON is not usable on its own: gold
rules carry values the intent does not determine (priority, ODL `id` and `flow-name`, Floodlight
`name`). ibn-llm already has a scorer for this, `src/parser/semantic_evaluator.py`, which separates
those metadata fields and checks packet-space and action equivalence. The kit uses the subject's own
scorer rather than writing a new one.

Correct (headline metric) = `semantic_equivalence or raw_exact_match` from
`evaluate_translation_semantics(predicted, expected, controller)`. The `or raw_exact_match` part
matters for 10 items whose gold rule the evaluator cannot map to its canonical form (IPv6, VLAN and
queue features: rows 039, 044, 047 across controllers); for those, only a literal match counts.

## Three label problems found while building the set

1. 18 gold rules fail the parser's own schema (9 ONOS rules without `treatment`, 9 Floodlight rules
   without `actions`; all are drop rules). `translate_intent` would reject a model output identical
   to the gold answer as schema-invalid. These items measure the parser's schema, not the model, so
   they are excluded from the headline set and reported separately.
2. The few-shot prompt is not independent of the data. The code comment says the examples are
   "deliberately synthetic (different switch/IP/port values than any real IBNBench Intent2Flow
   row)". For Ryu that is not true: rows 1 and 3 are the few-shot intents verbatim, and 4 more Ryu
   rows have a gold rule identical to a few-shot output. These 6 items are excluded from the headline
   set.
3. 10 gold rules are outside the evaluator's canonical model (see above).

Headline set: 178 of 202 items (202 minus 18 schema, minus 6 leaked; the two groups do not overlap).
All metrics are also reported on the full 202.
