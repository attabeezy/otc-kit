# Capture record format (version 1)

`o2c.capture` writes one JSON object per line: one line per input item, per arm, per repetition.
Records are redacted before they are written (same patterns as `_shared/TRACE_FORMAT.md`: Anthropic,
OpenRouter, OpenAI and GitHub keys, email addresses, the home path prefix). `api_key`,
`extra_headers` and `timeout` are dropped from requests before hashing and writing.

## Item record

| Field | Type | Notes |
| --- | --- | --- |
| v | int | 1 |
| kind | str | `item` |
| sweep_id | str | Identifies one sweep, for example `ibn-2026-12-29-a` |
| arm | str | Arm ID (see the case study), for example `V1_gpt41nano_openrouter` |
| rep | int | 0-based repetition |
| item_id | str | Input item ID, for example `ryu-007` |
| ts | str | ISO-8601 UTC at the end of the item |
| wall_s | float | Wall time for the whole item, including parsing |
| calls | list | Every model call the code made for this item (below) |
| output | any | What the code under test returned (JSON-serialised), or `null` on error |
| error | str or null | `ExceptionType: message` if the code raised |
| error_type | str or null | Exception class name |
| grade | object or null | Written by the grader, never by the code under test: `{"correct": bool, ...}` |
| meta | object | Optional: model, branch, settings for the arm |

## Call entry (inside `calls`)

| Field | Type | Notes |
| --- | --- | --- |
| provider | str | `openrouter` (OpenAI-compatible client) or `anthropic` |
| request | object | The keyword arguments passed to `chat.completions.create` or `messages.create` |
| request_sha256 | str | sha256 of the canonical JSON of `request` (sorted keys, `(",", ":")` separators); replay key |
| latency_s | float | Time spent inside the SDK call |
| error | str or null | Set if the SDK call raised (API error, network error) |
| response | object or null | Normalised response (below) |

## Normalised response

| Field | OpenAI-style source | Claude source |
| --- | --- | --- |
| text | `choices[0].message.content` | concatenation of `text` blocks |
| stop_reason | `finish_reason` mapped: stop to `end_turn`, length to `max_tokens`, tool_calls to `tool_use`, content_filter to `refusal` | `stop_reason` |
| raw_stop | `finish_reason` | `stop_reason` |
| stop_details | absent | `stop_details` (refusals only) |
| content_types | `["text"]` if text else `[]` | block types in order, for example `["thinking", "text"]` |
| usage.input_tokens | `prompt_tokens - cached_tokens` | `input_tokens` (uncached) |
| usage.output_tokens | `completion_tokens` | `output_tokens` (includes thinking) |
| usage.cache_read_input_tokens | `prompt_tokens_details.cached_tokens` | `cache_read_input_tokens` |
| usage.cache_creation_input_tokens | 0 | `cache_creation_input_tokens` |
| provider_cost_usd | `usage.cost` when OpenRouter returns it | null |
| model | `model` | `model` |

## Cost

`o2c.parity` prices each call with `o2c.pricing.PRICES` (`api_usage_x_price`), except OpenRouter calls
that carry `provider_cost_usd`, which use that figure (`openrouter_usage`). The same `cost_source`
values go into `ledger.csv`.
