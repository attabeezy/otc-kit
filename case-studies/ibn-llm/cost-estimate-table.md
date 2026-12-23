| Plan | Arm | Model | Calls | max_tokens | Input tok | Output tok low / mid / high | Cost USD low / mid / high |
| --- | --- | --- | --- | --- | --- | --- | --- |
| pilot | V1_openai_source | openai/gpt-4.1-nano | 5 | 512 | 1065 | 162 / 162 / 2560 | 0.0002 / 0.0002 / 0.0011 |
| pilot | V2_haiku55_native (= N3_new_code_haiku55) | claude-haiku-5-5 | 5 | 4096 | 1373 | 211 / 1711 / 20480 | 0.0002 / 0.0010 / 0.0104 |
| pilot | V3_sonnet55_native | claude-sonnet-5-5 | 5 | 4096 | 1373 | 211 / 1711 / 20480 | 0.0049 / 0.0199 / 0.2075 |
| pilot | N1_old_route_haiku45 | anthropic/claude-haiku-4.5 | 5 | 512 | 1065 | 162 / 162 / 2560 | 0.0019 / 0.0019 / 0.0139 |
| pilot | N2_new_code_haiku45 | claude-haiku-4-5 | 5 | 512 | 1065 | 162 / 162 / 2560 | 0.0019 / 0.0019 / 0.0139 |
| pilot | N3_new_code_haiku55 | claude-haiku-5-5 | 5 | 4096 | 1373 | 211 / 1711 / 20480 | 0.0002 / 0.0010 / 0.0104 |
| full | V1_openai_source | openai/gpt-4.1-nano | 606 | 512 | 154740 | 37959 / 37959 / 310272 | 0.0307 / 0.0307 / 0.1396 |
| full | V2_haiku55_native (= N3_new_code_haiku55) | claude-haiku-5-5 | 606 | 4096 | 199707 | 49365 / 231165 / 2482176 | 0.2233 / 0.6778 / 6.3053 |
| full | V3_sonnet55_native | claude-sonnet-5-5 | 606 | 4096 | 199707 | 49365 / 231165 / 2482176 | 0.8931 / 2.7111 / 25.2212 |
| full | N1_old_route_haiku45 | anthropic/claude-haiku-4.5 | 606 | 512 | 154740 | 37959 / 37959 / 310272 | 0.3445 / 0.3445 / 1.7061 |
| full | N2_new_code_haiku45 | claude-haiku-4-5 | 606 | 512 | 154740 | 37959 / 37959 / 310272 | 0.3445 / 0.3445 / 1.7061 |
| full | N3_new_code_haiku55 | claude-haiku-5-5 | 606 | 4096 | 199707 | 49365 / 231165 / 2482176 | 0.2233 / 0.6778 / 6.3053 |
| headline | V1_openai_source | openai/gpt-4.1-nano | 534 | 512 | 137352 | 34551 / 34551 / 273408 | 0.0276 / 0.0276 / 0.1231 |
| headline | V2_haiku55_native (= N3_new_code_haiku55) | claude-haiku-5-5 | 534 | 4096 | 177279 | 44916 / 205116 / 2187264 | 0.2009 / 0.6014 / 5.5568 |
| headline | V3_sonnet55_native | claude-sonnet-5-5 | 534 | 4096 | 177279 | 44916 / 205116 / 2187264 | 0.8037 / 2.4057 / 22.2272 |
| headline | N1_old_route_haiku45 | anthropic/claude-haiku-4.5 | 534 | 512 | 137352 | 34551 / 34551 / 273408 | 0.3101 / 0.3101 / 1.5044 |
| headline | N2_new_code_haiku45 | claude-haiku-4-5 | 534 | 512 | 137352 | 34551 / 34551 / 273408 | 0.3101 / 0.3101 / 1.5044 |
| headline | N3_new_code_haiku55 | claude-haiku-5-5 | 534 | 4096 | 177279 | 44916 / 205116 / 2187264 | 0.2009 / 0.6014 / 5.5568 |
