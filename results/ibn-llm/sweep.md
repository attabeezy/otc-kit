# ibn-llm parity sweep (ibn-sweep-20261223)

Date 2026-12-23, kit commit 849f5ce. Source `results/ibn-llm/2026-12-23-sweep.json`, made by `scripts/sweep_report.py` from records written by `scripts/run_ibn_arm.py`. Correct means ibn-llm's semantic evaluator found the output equivalent to the gold rule (`semantic_equivalence or raw_exact_match`).

## Headline: correctness on the 178 headline items

| Arm | Rep 0 | Rep 1 | Rep 2 | Mean | Items right in all reps | in no rep | mixed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| N1_old_route_haiku45 | 112 of 178 | 111 of 178 | 110 of 178 | 62.4% | 109 | 66 | 3 |
| N2_new_code_haiku45 | 111 of 178 | 113 of 178 | 111 of 178 | 62.7% | 109 | 64 | 5 |
| N3_new_code_haiku55 | 130 of 178 | 128 of 178 | 129 of 178 | 72.5% | 127 | 47 | 4 |
| V1_openai_source | 88 of 178 | 88 of 178 | 86 of 178 | 49.1% | 70 | 72 | 36 |
| V3_sonnet55_native | 140 of 178 | 138 of 178 | 141 of 178 | 78.5% | 138 | 36 | 4 |

## Excluded items (24: gold fails the parser's schema, or prompt leak)

| Arm | Rep 0 | Rep 1 | Rep 2 |
| --- | --- | --- | --- |
| N1_old_route_haiku45 | 20 of 24 | 19 of 24 | 20 of 24 |
| N2_new_code_haiku45 | 19 of 24 | 19 of 24 | 19 of 24 |
| N3_new_code_haiku55 | 21 of 24 | 20 of 24 | 21 of 24 |
| V1_openai_source | 18 of 24 | 18 of 24 | 21 of 24 |
| V3_sonnet55_native | not run | not run | not run |

## Output shape

| Arm | Item runs | Fenced JSON replies | Replies with a thinking block | Max output tokens |
| --- | --- | --- | --- | --- |
| N1_old_route_haiku45 | 606 | 0 | 0 | 316 |
| N2_new_code_haiku45 | 606 | 549 | 0 | 316 |
| N3_new_code_haiku55 | 606 | 0 | 336 | 822 |
| V1_openai_source | 606 | 0 | 0 | 236 |
| V3_sonnet55_native | 534 | 0 | 0 | 327 |

## All metrics, per rep (all 202 items, or 178 for V3)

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

Spend: Anthropic $1.8944, OpenRouter $0.5904.

