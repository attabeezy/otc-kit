# ibn-llm live pilot (ibn-pilot-20261223)

Date 2026-12-23, kit commit 97af1d1. 5 headline items (ryu-005, onos-015, odl-025, floodlight-035, onos-045), 1 run per arm. Spend: Anthropic $0.0174, OpenRouter $0.0050. Source: `results/ibn-llm/2026-12-23-pilot.json`, produced by `scripts/pilot_report.py` from records written by `scripts/run_ibn_arm.py`.

Five items is a pilot for cost and failure modes, not a quality comparison.

| Metric | N1_old_route_haiku45 r0 | N2_new_code_haiku45 r0 | N3_new_code_haiku55 r0 | V1_openai_source r0 | V3_sonnet55_native r0 |
| --- | --- | --- | --- | --- | --- |
| Items | 5 | 5 | 5 | 5 | 5 |
| Parse success | 5 of 5 (100%) | 5 of 5 (100%) | 5 of 5 (100%) | 5 of 5 (100%) | 5 of 5 (100%) |
| Schema valid | 5 of 5 (100%) | 5 of 5 (100%) | 5 of 5 (100%) | 5 of 5 (100%) | 5 of 5 (100%) |
| Correct vs labels | 4 of 5 (80%) | 4 of 5 (80%) | 5 of 5 (100%) | 4 of 5 (80%) | 4 of 5 (80%) |
| Truncated (max_tokens) | 0 | 0 | 0 | 0 | 0 |
| Refusals | 0 | 0 | 0 | 0 | 0 |
| Call errors | 0 | 0 | 0 | 0 | 0 |
| Median latency s | 2.38 | 2.13 | 2.55 | 1.98 | 2.38 |
| Mean input tokens | 352 | 352 | 478 | 323 | 478 |
| Mean output tokens | 117 | 117 | 199 | 96 | 144 |
| Cost per item USD | 0.000937 | 0.000938 | 0.000147 | 0.000071 | 0.002396 |
| Cost source | openrouter_usage | api_usage_x_price | api_usage_x_price | openrouter_usage | api_usage_x_price |

| Arm | Fenced JSON replies | Replies with a thinking block | Max output tokens |
| --- | --- | --- | --- |
| N1_old_route_haiku45 | 0 of 5 | 0 of 5 | 178 |
| N2_new_code_haiku45 | 5 of 5 | 0 of 5 | 179 |
| N3_new_code_haiku55 | 0 of 5 | 2 of 5 | 374 |
| V1_openai_source | 0 of 5 | 0 of 5 | 132 |
| V3_sonnet55_native | 0 of 5 | 0 of 5 | 227 |

Agreement of parsed outputs (exact):

- N1_vs_N2: 4 of 5; differ on ['onos-015']
- N2_vs_N3: 3 of 5; differ on ['odl-025', 'onos-015']
- V1_vs_V3: 3 of 5; differ on ['onos-015', 'ryu-005']

Projected cost from measured usage (mean cost per call x calls; 'at max' uses the most expensive pilot call):

| Arm | Provider | full_202x3 | headline_178x1 | sample_30x3 | headline_178x3 |
| --- | --- | --- | --- | --- | --- |
| N1_old_route_haiku45 | openrouter | $0.568 (max $0.783) | $0.167 (max $0.230) | $0.084 (max $0.116) | $0.500 (max $0.690) |
| N2_new_code_haiku45 | anthropic | $0.568 (max $0.786) | $0.167 (max $0.231) | $0.084 (max $0.117) | $0.501 (max $0.693) |
| N3_new_code_haiku55 | anthropic | $0.089 (max $0.147) | $0.026 (max $0.043) | $0.013 (max $0.022) | $0.079 (max $0.130) |
| V1_openai_source | openrouter | $0.043 (max $0.054) | $0.013 (max $0.016) | $0.006 (max $0.008) | $0.038 (max $0.048) |
| V3_sonnet55_native | anthropic | $1.452 (max $2.052) | $0.426 (max $0.603) | $0.216 (max $0.305) | $1.279 (max $1.808) |
