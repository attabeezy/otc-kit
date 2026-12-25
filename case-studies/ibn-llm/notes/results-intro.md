Sweep `ibn-sweep-20261223`, run on 2026-12-23:

- N1, N2, N3 and V1: all 202 labelled items x 3 reps.
- V3 (Sonnet 5.5): the 178 headline items x 3 reps, as approved.

Raw records: `results/ibn-llm/raw/`. Summary: `results/ibn-llm/sweep.md` and
`results/ibn-llm/2026-12-23-sweep.json` (`scripts/sweep_report.py`). This file comes from
`o2c results` (src/o2c/report.py).

"Correct" means ibn-llm's own semantic evaluator found the output equivalent to the gold rule
(`semantic_equivalence or raw_exact_match`).

## Finding: the route changed the output shape

Same model (Haiku 4.5), same prompt, same `max_tokens`:

| Route | JSON replies wrapped in markdown fences |
| --- | --- |
| Native API (N2) | 549 of 606 |
| OpenRouter with `response_format={"type": "json_object"}` (N1) | 0 of 606 |

ibn-llm strips fences before parsing, so parse success stayed at 202 of 202 per rep for both arms,
and correctness showed no detectable change. Code that called `json.loads` on the raw text would
have failed on about 91% of calls after the migration. Haiku 5.5, Sonnet 5.5 and gpt-4.1-nano
returned no fenced replies. The Skill now says to keep fence stripping (mapping rows 11 and 29).

## Headline: correctness on the 178 headline items (per rep, out of 178)

| Arm | What changes | Rep 0 | Rep 1 | Rep 2 | Mean |
| --- | --- | --- | --- | --- | --- |
| N1 old code, OpenRouter, Haiku 4.5 | baseline | 112 | 111 | 110 | 62.4% |
| N2 new code, native, Haiku 4.5 | code only | 111 | 113 | 111 | 62.7% |
| N3 = V2 new code, native, Haiku 5.5 | model | 130 | 128 | 129 | 72.5% |
| V1 old code, OpenRouter, gpt-4.1-nano | vendor baseline | 88 | 88 | 86 | 49.1% |
| V3 new code, native, Sonnet 5.5 | vendor, larger model | 140 | 138 | 141 | 78.5% |

What the table shows:

- **Code change (N1 to N2).** No detectable change in correctness on these 178 items: 6 items
  differ in how many reps are right, with 1 majority flip each way (ryu-049 up, ryu-022 down).
  108 items are right in all 3 reps in both arms. The output shape did change (fences, above).
  Only `translate_intent` was exercised live; `_parse_via_llm` has mocked tests and
  `verify_llm_access.py` has none.
- **Model change plus the settings it requires (N2 to N3).** 15 to 19 more items right per rep.
  N3 also moves `max_tokens` from 512 to 4096 and sets `effort` low. Haiku 4.5 rejects `effort`,
  and 512 would truncate Haiku 5.5 (its largest reply was 822 output tokens), so the settings
  cannot be held fixed.
- **Vendor case.** gpt-4.1-nano is right on 49.1% of items, Haiku 5.5 on 72.5%, Sonnet 5.5 on 78.5%.
  Sonnet 5.5's 2 parse failures (ryu-044, reps 1 and 2) were prose replies explaining that it
  could only return one JSON object for a two-part intent. Their `stop_reason` was `end_turn`, so
  they count as parse failures, not refusals.
- **Truncation, refusals, call errors.** None, in any arm or rep.

The 24 excluded items (gold fails the parser's own schema, or the intent leaks into the prompt)
are reported separately in `results/ibn-llm/sweep.md`, for example N1 20 / 19 / 20 of 24. V3 did
not run them.

## Agent review of disagreements (30-item sample)

- Sample: 30 headline items, chosen with `random.Random(20261223)`, rep 0. Every disagreement in
  the sample was reviewed, for four pairs.
- Reviewer: the builder agent (Claude), not a human. Verdicts and reasons are in
  `case-studies/ibn-llm/review/verdicts.json`; the outputs are in `review/review-sheet.md`.

| Pair | Differ | Equivalent | Candidate better | Baseline better | Both wrong | Evaluator wrong |
| --- | --- | --- | --- | --- | --- | --- |
| N1 vs N2 (code) | 6 of 30 | 3 | 1 | 0 | 2 | 0 |
| N2 vs N3 (model) | 16 of 30 | 4 | 6 | 5 | 1 | 2 |
| V1 vs N3 (vendor) | 17 of 30 | 3 | 9 | 3 | 2 | 1 |
| V1 vs V3 (vendor) | 18 of 30 | 5 | 9 | 1 | 3 | 1 (2 uncertain) |

Review findings:

- **N1 vs N2.** None of the six differences comes from the migration. The one "candidate better"
  item (ryu-049) is sampling variation: N2 itself gets it wrong in rep 1.
- **Floodlight `enqueue`.** Haiku 5.5 writes Floodlight queue actions as `enqueue=port:queue`.
  - This is an OpenFlow 1.0 action. OpenFlow 1.3 has no enqueue (loxigen `standard-1.0` vs
    `standard-1.3`), and ibn-llm targets OpenFlow 1.3 (`src/controller/runtime.py`).
  - So the evaluator's "wrong" is right for this project.
  - All 15 such N3 outputs in rep 0 were reviewed (`review/enqueue-review.json`, sources cited
    there). 14 would be valid on an OpenFlow 1.0 switch. One also uses `set_vlan_id`, which is not
    a Floodlight action key.
  - Sensitivity only, not a headline number: on an OpenFlow 1.0 target, N3's rep 0 would be 144 of
    178 instead of 130.
  - Correction: an earlier version of this review called these evaluator false negatives. That came
    from the reviewer's memory of Floodlight syntax and ignored the OpenFlow version; the
    documentation check reversed it.
- **IPv6.** The ONOS semantic check returns `SCHEMA_ERROR` on IPv6 criteria, so those items count
  as correct only on an exact match, priority included (onos-039).
- **False positive.** One: ryu-038, where N2 omits the `eth_type` prerequisite that OpenFlow
  requires.
