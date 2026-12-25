# ibn-llm results: parity sweep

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

## Parity

| Metric | N1_old_route_haiku45 r0 | N1_old_route_haiku45 r1 | N1_old_route_haiku45 r2 | N2_new_code_haiku45 r0 | N2_new_code_haiku45 r1 | N2_new_code_haiku45 r2 | N3_new_code_haiku55 r0 | N3_new_code_haiku55 r1 | N3_new_code_haiku55 r2 | V1_openai_source r0 | V1_openai_source r1 | V1_openai_source r2 | V3_sonnet55_native r0 | V3_sonnet55_native r1 | V3_sonnet55_native r2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Items | 202 | 202 | 202 | 202 | 202 | 202 | 202 | 202 | 202 | 202 | 202 | 202 | 178 | 178 | 178 |
| Parse success | 202 of 202 (100%) | 202 of 202 (100%) | 202 of 202 (100%) | 202 of 202 (100%) | 202 of 202 (100%) | 202 of 202 (100%) | 202 of 202 (100%) | 202 of 202 (100%) | 202 of 202 (100%) | 202 of 202 (100%) | 202 of 202 (100%) | 202 of 202 (100%) | 178 of 178 (100%) | 177 of 178 (99.4%) | 177 of 178 (99.4%) |
| Schema valid | 201 of 202 (99.5%) | 202 of 202 (100%) | 202 of 202 (100%) | 201 of 202 (99.5%) | 202 of 202 (100%) | 202 of 202 (100%) | 199 of 202 (98.5%) | 198 of 202 (98.0%) | 199 of 202 (98.5%) | 198 of 202 (98.0%) | 201 of 202 (99.5%) | 200 of 202 (99.0%) | 178 of 178 (100%) | 177 of 178 (99.4%) | 177 of 178 (99.4%) |
| Correct vs labels | 132 of 202 (65.3%) | 130 of 202 (64.4%) | 130 of 202 (64.4%) | 130 of 202 (64.4%) | 132 of 202 (65.3%) | 130 of 202 (64.4%) | 151 of 202 (74.8%) | 148 of 202 (73.3%) | 150 of 202 (74.3%) | 106 of 202 (52.5%) | 106 of 202 (52.5%) | 107 of 202 (53.0%) | 140 of 178 (78.7%) | 138 of 178 (77.5%) | 141 of 178 (79.2%) |
| Truncated (max_tokens) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Refusals | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Call errors | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Median latency s | 2.00 | 1.57 | 1.68 | 2.14 | 1.82 | 1.95 | 2.37 | 2.01 | 2.27 | 2.05 | 1.72 | 1.89 | 2.67 | 2.31 | 2.53 |
| Mean input tokens | 345 | 345 | 345 | 345 | 345 | 345 | 464 | 464 | 464 | 315 | 315 | 315 | 467 | 467 | 467 |
| Mean output tokens | 112 | 112 | 112 | 112 | 113 | 112 | 246 | 242 | 247 | 94 | 93 | 93 | 139 | 139 | 140 |
| Cost per item USD | 0.000907 | 0.000903 | 0.000906 | 0.000903 | 0.000911 | 0.000905 | 0.000170 | 0.000167 | 0.000170 | 0.000069 | 0.000069 | 0.000069 | 0.002322 | 0.002327 | 0.002334 |
| Cost source | openrouter_usage | openrouter_usage | openrouter_usage | api_usage_x_price | api_usage_x_price | api_usage_x_price | api_usage_x_price | api_usage_x_price | api_usage_x_price | openrouter_usage | openrouter_usage | openrouter_usage | api_usage_x_price | api_usage_x_price | api_usage_x_price |

## Differences

N1_old_route_haiku45 vs N2_new_code_haiku45: identical parsed output on 163 of 202 items.

| Item | N1_old_route_haiku45 correct | N2_new_code_haiku45 correct | N2_new_code_haiku45 error or grader category |
| --- | --- | --- | --- |
| floodlight-004 | True | True | METADATA_DISCREPANCY |
| floodlight-009 | True | True | METADATA_DISCREPANCY |
| floodlight-010 | True | True | METADATA_DISCREPANCY |
| floodlight-012 | True | True | METADATA_DISCREPANCY |
| floodlight-014 | True | True | METADATA_DISCREPANCY |
| floodlight-015 | True | True | METADATA_DISCREPANCY |
| floodlight-021 | True | True | METADATA_DISCREPANCY |
| floodlight-027 | True | True | METADATA_DISCREPANCY |
| floodlight-028 | True | True | METADATA_DISCREPANCY |
| floodlight-038 | True | True | METADATA_DISCREPANCY |
| floodlight-040 | True | True | METADATA_DISCREPANCY |
| floodlight-041 | True | False | SCHEMA_ERROR |
| odl-000 | False | False | WRONG_MATCH_VALUE |
| odl-001 | False | False | MISSING_MATCH_FIELD |
| odl-012 | False | False | SCHEMA_ERROR |
| odl-022 | False | False | SCHEMA_ERROR |
| odl-044 | False | False | SCHEMA_ERROR |
| odl-047 | False | False | SCHEMA_ERROR |
| odl-050 | True | True | METADATA_DISCREPANCY |
| onos-004 | True | True | METADATA_DISCREPANCY |
| ... 19 more | | | |

N2_new_code_haiku45 vs N3_new_code_haiku55: identical parsed output on 83 of 202 items.

| Item | N2_new_code_haiku45 correct | N3_new_code_haiku55 correct | N3_new_code_haiku55 error or grader category |
| --- | --- | --- | --- |
| floodlight-004 | True | True | METADATA_DISCREPANCY |
| floodlight-005 | True | True | METADATA_DISCREPANCY |
| floodlight-006 | True | False | SCHEMA_ERROR |
| floodlight-007 | True | False | SCHEMA_ERROR |
| floodlight-009 | True | True | METADATA_DISCREPANCY |
| floodlight-010 | True | True | METADATA_DISCREPANCY |
| floodlight-012 | True | True | METADATA_DISCREPANCY |
| floodlight-014 | True | False | SCHEMA_ERROR |
| floodlight-015 | True | False | SCHEMA_ERROR |
| floodlight-016 | True | True | METADATA_DISCREPANCY |
| floodlight-020 | True | True | METADATA_DISCREPANCY |
| floodlight-022 | True | False | SCHEMA_ERROR |
| floodlight-023 | True | False | SCHEMA_ERROR |
| floodlight-026 | True | True | METADATA_DISCREPANCY |
| floodlight-027 | True | True | METADATA_DISCREPANCY |
| floodlight-029 | True | False | SCHEMA_ERROR |
| floodlight-030 | True | False | SCHEMA_ERROR |
| floodlight-033 | True | True | METADATA_DISCREPANCY |
| floodlight-034 | True | False | SCHEMA_ERROR |
| floodlight-036 | True | False | SCHEMA_ERROR |
| ... 99 more | | | |

V1_openai_source vs N3_new_code_haiku55: identical parsed output on 57 of 202 items.

| Item | V1_openai_source correct | N3_new_code_haiku55 correct | N3_new_code_haiku55 error or grader category |
| --- | --- | --- | --- |
| floodlight-000 | False | False | SCHEMA_ERROR |
| floodlight-002 | True | True | METADATA_DISCREPANCY |
| floodlight-004 | True | True | METADATA_DISCREPANCY |
| floodlight-005 | True | True | METADATA_DISCREPANCY |
| floodlight-006 | False | False | SCHEMA_ERROR |
| floodlight-007 | False | False | SCHEMA_ERROR |
| floodlight-010 | True | True | METADATA_DISCREPANCY |
| floodlight-011 | True | True | METADATA_DISCREPANCY |
| floodlight-012 | True | True | METADATA_DISCREPANCY |
| floodlight-013 | False | True | METADATA_DISCREPANCY |
| floodlight-014 | True | False | SCHEMA_ERROR |
| floodlight-015 | False | False | SCHEMA_ERROR |
| floodlight-016 | True | True | METADATA_DISCREPANCY |
| floodlight-018 | False | True | METADATA_DISCREPANCY |
| floodlight-020 | True | True | METADATA_DISCREPANCY |
| floodlight-021 | False | True | METADATA_DISCREPANCY |
| floodlight-022 | True | False | SCHEMA_ERROR |
| floodlight-023 | False | False | SCHEMA_ERROR |
| floodlight-026 | True | True | METADATA_DISCREPANCY |
| floodlight-027 | True | True | METADATA_DISCREPANCY |
| ... 125 more | | | |

V1_openai_source vs V3_sonnet55_native: identical parsed output on 54 of 178 items.

| Item | V1_openai_source correct | V3_sonnet55_native correct | V3_sonnet55_native error or grader category |
| --- | --- | --- | --- |
| floodlight-000 | False | True | METADATA_DISCREPANCY |
| floodlight-002 | True | True | METADATA_DISCREPANCY |
| floodlight-005 | True | True | METADATA_DISCREPANCY |
| floodlight-006 | False | True | METADATA_DISCREPANCY |
| floodlight-007 | False | True | METADATA_DISCREPANCY |
| floodlight-011 | True | True | METADATA_DISCREPANCY |
| floodlight-013 | False | True | METADATA_DISCREPANCY |
| floodlight-015 | False | True | METADATA_DISCREPANCY |
| floodlight-018 | False | True | METADATA_DISCREPANCY |
| floodlight-021 | False | True | METADATA_DISCREPANCY |
| floodlight-023 | False | True | METADATA_DISCREPANCY |
| floodlight-028 | True | True | METADATA_DISCREPANCY |
| floodlight-031 | True | True | METADATA_DISCREPANCY |
| floodlight-034 | True | True | METADATA_DISCREPANCY |
| floodlight-036 | False | True | METADATA_DISCREPANCY |
| floodlight-037 | False | True | METADATA_DISCREPANCY |
| floodlight-039 | False | False | SCHEMA_ERROR |
| floodlight-041 | False | True | METADATA_DISCREPANCY |
| floodlight-043 | False | True | METADATA_DISCREPANCY |
| floodlight-045 | False | True | METADATA_DISCREPANCY |
| ... 104 more | | | |

## Cost and latency

| Arm | Calls | Cost USD | Cost per item USD | Median latency s | Cost source |
| --- | --- | --- | --- | --- | --- |
| N1_old_route_haiku45 r0 | 202 | 0.183228 | 0.000907 | 2.00 | openrouter_usage |
| N1_old_route_haiku45 r1 | 202 | 0.182433 | 0.000903 | 1.57 | openrouter_usage |
| N1_old_route_haiku45 r2 | 202 | 0.183033 | 0.000906 | 1.68 | openrouter_usage |
| N2_new_code_haiku45 r0 | 202 | 0.182363 | 0.000903 | 2.14 | api_usage_x_price |
| N2_new_code_haiku45 r1 | 202 | 0.184048 | 0.000911 | 1.82 | api_usage_x_price |
| N2_new_code_haiku45 r2 | 202 | 0.182793 | 0.000905 | 1.95 | api_usage_x_price |
| N3_new_code_haiku55 r0 | 202 | 0.034244 | 0.000170 | 2.37 | api_usage_x_price |
| N3_new_code_haiku55 r1 | 202 | 0.033782 | 0.000167 | 2.01 | api_usage_x_price |
| N3_new_code_haiku55 r2 | 202 | 0.034285 | 0.000170 | 2.27 | api_usage_x_price |
| V1_openai_source r0 | 202 | 0.013934 | 0.000069 | 2.05 | openrouter_usage |
| V1_openai_source r1 | 202 | 0.013896 | 0.000069 | 1.72 | openrouter_usage |
| V1_openai_source r2 | 202 | 0.013865 | 0.000069 | 1.89 | openrouter_usage |
| V3_sonnet55_native r0 | 178 | 0.413266 | 0.002322 | 2.67 | api_usage_x_price |
| V3_sonnet55_native r1 | 178 | 0.414216 | 0.002327 | 2.31 | api_usage_x_price |
| V3_sonnet55_native r2 | 178 | 0.415366 | 0.002334 | 2.53 | api_usage_x_price |
