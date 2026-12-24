# OpenAI-style chat completions to the Claude Messages API: mapping reference

Scope: Python, `openai` SDK `chat.completions.create` (direct, via OpenRouter, or via LiteLLM) to the
`anthropic` Python SDK `messages.create`. Checked on 2026-12-23. Target models: `claude-haiku-4-5`,
`claude-haiku-5-5`, `claude-sonnet-5-5`.

Every row names its source. Where the spec's mapping table (openai-to-claude-kit.md sec. 5)
disagrees with the project decision log (D), D wins and the row says so.

## Sources

| Key | Source |
| --- | --- |
| R | claude-api skill 2.1.353, `python/claude-api/README.md` |
| T | claude-api skill 2.1.353, `python/claude-api/tool-use.md` |
| S | claude-api skill 2.1.353, `python/claude-api/streaming.md` |
| M | claude-api skill 2.1.353, `shared/model-migration.md` (section named in the row) |
| C | claude-api skill 2.1.353, `shared/tool-use-concepts.md` |
| P | claude-api skill 2.1.353, `shared/prompt-caching.md` |
| U | claude-api skill 2.1.353, `python/claude-api/sdk-upgrade.md` |
| K | claude-api skill 2.1.353, `SKILL.md` (model table, thinking table) |
| D | Project decision log, 2026-12-23 (verified model facts and corrections; not part of this repository) |
| V | Local check of installed packages: `anthropic` 2.25.0 `Messages.create` signature; `openai` 3.76.1 type definitions (`types/chat/chat_completion.py`, `types/completion_usage.py`) |

## Request side

| # | OpenAI-style | Claude Messages API | Hazard | Source |
| --- | --- | --- | --- | --- |
| 1 | `openai.OpenAI(api_key=..., base_url="https://openrouter.ai/api/v1")` | `anthropic.Anthropic()` (reads `ANTHROPIC_API_KEY`, or `ANTHROPIC_AUTH_TOKEN`, or an `ant auth login` profile). Do not point the Anthropic client at an OpenAI-compatible URL. | Env var name changes (`OPENROUTER_API_KEY` to `ANTHROPIC_API_KEY`); code that reads `os.environ[...]` at call time raises `KeyError` if not updated | R (Client Initialization), K (Output Requirement: never fall back to OpenAI-compatible shims) |
| 2 | `openai.AsyncOpenAI(...)` | `anthropic.AsyncAnthropic()` | Same as 1 | R |
| 3 | `model="anthropic/claude-haiku-4.5"` (OpenRouter slug) | `model="claude-haiku-4-5"`; `claude-haiku-5-5`, `claude-sonnet-5-5`. Exact IDs, no date suffix | OpenRouter slugs use dots and a vendor prefix; native IDs use dashes. A wrong ID is a 404 `NotFoundError` | K (Current Models), D (Verified facts) |
| 4 | `{"role": "system", "content": ...}` or `{"role": "developer", "content": ...}` inside `messages` | Top-level `system=` string or list of text blocks | `developer` is OpenAI's newer name for the system-level role (`ChatCompletionDeveloperMessageParam`); the Messages API has no `developer` role (roles are `user` and `assistant`, plus mid-conversation `system` as below). Several leading system or developer messages must be merged in order (the rules join them with blank lines). A `role: "system"` entry inside `messages` is accepted only mid-conversation, on listed models (Haiku 5.5 and Sonnet 5.5 yes; Haiku 4.5 is not listed), never as `messages[0]` | R (System Prompts; Mid-conversation system messages), V (`openai` `types/chat/chat_completion_developer_message_param.py`) |
| 5 | `max_tokens` optional (`max_completion_tokens` on newer OpenAI models) | `max_tokens` is a required argument | On Haiku 5.5 and Sonnet 5.5 thinking is on by default and counts toward `max_tokens`; a cap sized for the answer alone can end with `stop_reason: "max_tokens"` after a thinking block and before any text. ibn-llm uses 512. Spec row "low limits truncate" is correct and sharper than stated | V (signature), M (Haiku 5.5: Thinking is on by default), D (correction 1) |
| 6 | `temperature`, `top_p` | Omit. Haiku 4.5 accepts them on API version 2023-06-01. Haiku 5.5 and Sonnet 5.5 return 400 for non-default values. All models return 400 on API version 2026-10-21. `anthropic` 2.x `messages.create` has no `temperature`/`top_p`/`top_k` parameters at all (passing one is a `TypeError`); only `extra_body` can still send them | A `temperature=0` "for determinism" disappears; parity runs must expect more variation. Spec row says "restricted on some current models"; the decision log (D, correction 2) and the SDK signature make it stricter | M (Haiku 5.5 breaking change 2), U (sampling parameters), V, D (correction 2) |
| 7 | `stop=[...]` | `stop_sequences=[...]` | `stop_reason` becomes `"stop_sequence"` and `stop_sequence` holds the match | V, R (Stop Reasons) |
| 8 | `n > 1` | No equivalent | Stop and ask. Code that reads `choices[1:]` has no target | V (no `n` parameter) |
| 9 | `logprobs`, `top_logprobs`, `logit_bias` | No equivalent | Stop and ask if behaviour depends on them | V (no such parameters) |
| 10 | `seed`, `frequency_penalty`, `presence_penalty` | No equivalent | Drop and record; affects determinism claims | V |
| 11 | `response_format={"type": "json_object"}` | No exact equivalent. Options: (a) prompt for JSON and keep client-side parsing and validation; (b) `output_config={"format": {"type": "json_schema", "schema": ...}}` | `json_object` guarantees syntax only. `output_config.format` needs a full schema: `additionalProperties: false` on every object, no numeric or string-length constraints, no recursion. An open object such as ibn-llm's `match: {"type": "object"}` cannot be expressed as-is; a naive conversion with `additionalProperties: false` and no properties allows only `{}`. Whether OpenRouter honours `json_object` on the Anthropic route is not documented. In the ibn-llm sweep (Haiku 4.5, 202 items x 3 reps) the OpenRouter route returned bare JSON on 606 of 606 calls and the native API fenced 549 of 606, so the route changes the output shape | C (Structured Outputs; JSON Schema Limitations), T (Raw Schema) |
| 12 | `response_format={"type": "json_schema", "json_schema": {"schema": ..., "strict": true}}` | `output_config={"format": {"type": "json_schema", "schema": ...}}`, or `client.messages.parse(..., output_format=PydanticModel)` | Top-level `output_format` on `create` is deprecated; use `output_config.format`. Raw schemas are sent unchanged; the SDK strips unsupported constraints only for Pydantic models | T (Structured Outputs), C, M (All models, item 6) |
| 13 | `tools=[{"type": "function", "function": {"name", "description", "parameters"}}]` | `tools=[{"name", "description", "input_schema"}]`; `strict: true` goes on the tool object, not on `tool_choice` | The `function` wrapper is removed and `parameters` is renamed `input_schema`. With `strict: true` every object needs `additionalProperties: false` | T (Strict Tool Use), K (Tool Use Patterns) |
| 14 | `tool_choice="auto"` | Default `{"type": "auto"}` | `auto` does not guarantee a call; check for a `tool_use` block | T (Tool Choice) |
| 15 | `tool_choice="required"` or `{"type": "function", "function": {"name": ...}}` | `{"type": "any"}` or `{"type": "tool", "name": ...}` | 400 on Sonnet 5.5 and Opus 5.5. Accepted on Haiku 5.5 (the response then has no thinking block) and on Haiku 4.5. For Sonnet 5.5 use `auto` + `strict: true` + a prompt instruction, or structured outputs | T (Tool Choice), M (Haiku 5.5: Forced tool calls skip thinking), D (correction 2) |
| 16 | `tool_choice="none"` | `{"type": "none"}` | None | C (tool_choice) |
| 17 | `parallel_tool_calls=False` | `tool_choice={"type": "auto", "disable_parallel_tool_use": true}` | Means at most one call | C, M (Opus 5.5 breaking change 2) |
| 18 | Assistant prefill (last message `role: "assistant"`) | Not allowed on Haiku 5.5 or Sonnet 5.5 (400). Haiku 4.5 accepts it when thinking is off. Use `output_config.format` or a system instruction | Rare in OpenAI-style code, common in code already written for Claude | M (Haiku 5.5 breaking change 3), D (correction 2) |
| 19 | No thinking control (non-reasoning OpenAI models); `reasoning_effort` on reasoning models | Haiku 4.5: no thinking unless `thinking={"type": "enabled", "budget_tokens": N}`. Haiku 5.5: adaptive by default, `output_config={"effort": ...}` default `medium`, `disabled` accepted only at effort low/medium/high. Sonnet 5.5: adaptive by default, effort default `high`, `disabled` is a 400, use `{"type": "between_tools"}` at effort high or below | Code that never mentioned thinking now gets it on the 5.5 models: more output tokens, higher latency, and thinking blocks in `content` | K (Thinking & Effort table), M (Haiku 5.5; Sonnet 5.5 breaking change 1), D (correction 1) |
| 20 | Tool results: `{"role": "tool", "tool_call_id": ..., "content": ...}` one message per call | One `user` message whose content is a list of `{"type": "tool_result", "tool_use_id": ..., "content": ...}` blocks, all results in the same message; errors with `is_error: true` | Splitting results across messages trains the model away from parallel calls. Assistant turn must be appended as `response.content` (including thinking blocks, unmodified) | T (Multiple Tool Calls; Error Handling in Tool Results), K (Parallel tool use), M (Haiku 5.5: pass thinking blocks back) |
| 21 | `stream=True`, iterate chunks, read `chunk.choices[0].delta.content` | `with client.messages.stream(...) as s: for text in s.text_stream`; `s.get_final_message()` for the full message. Low level: `messages.create(..., stream=True)` yields typed events | Delta shape is completely different; tool-call deltas arrive as `input_json_delta` events. Stream for `max_tokens` above about 16K | S (Quick Start; Low-level), M (4.6 family item 4) |
| 22 | OpenAI SDK retries (`max_retries`) and exceptions `openai.RateLimitError`, `openai.APIConnectionError`, `openai.BadRequestError` | `anthropic.Anthropic(max_retries=...)` default 2; `anthropic.RateLimitError`, `anthropic.APIConnectionError`, `anthropic.BadRequestError`, `anthropic.APIStatusError` | `except openai.X` clauses silently stop matching after the swap | R (Retries; Error Handling) |
| 23 | OpenRouter extras: `extra_headers={"HTTP-Referer": ...}`, `extra_body={"provider": ...}` | Drop | None once off OpenRouter | (OpenRouter-only fields; nothing to map) |
| 24 | `litellm.completion(model="anthropic/...", ...)` | Either keep LiteLLM (it already routes to Anthropic) or call the `anthropic` SDK directly with rows 1 to 22 | LiteLLM translates parameters itself; this kit does not verify that translation. Treat a LiteLLM call site as a wrapper and migrate at the wrapper | Spec sec. 6 (agentdataset) |
| 31 | `user="..."`, or `metadata={...}` (OpenAI stores arbitrary string pairs) | `metadata={"user_id": "..."}` | Claude `metadata` has a single field, `user_id`; other keys are rejected. The rules keep `metadata` only when it is exactly `{"user_id": ...}` and mark everything else assist | V (`anthropic` 2.25.0 `types/metadata_param.py`: `MetadataParam` has only `user_id`) |

## Response side

| # | OpenAI-style | Claude Messages API | Hazard | Source |
| --- | --- | --- | --- | --- |
| 25 | `response.choices[0].message.content` (a string) | `response.content`, a list of blocks; join `b.text for b in response.content if b.type == "text"` | `content[0].text` breaks when the first block is `thinking` (Haiku 5.5, Sonnet 5.5 by default) | R (Basic Message Request), M (Haiku 5.5: read content blocks by type), D (correction 1) |
| 26 | `response.choices[0].message.tool_calls[i].function.arguments` (JSON string) | `block.input` on `tool_use` blocks (already a dict); `block.id`, `block.name` | `json.loads(arguments)` on a dict raises `TypeError` | T (Handling Tool Results) |
| 27 | `finish_reason` in `stop`, `length`, `tool_calls`, `content_filter`, `function_call` | `stop_reason` in `end_turn`, `stop_sequence`, `max_tokens`, `tool_use`, `pause_turn`, `refusal`. Map `stop` to `end_turn`/`stop_sequence`, `length` to `max_tokens`, `tool_calls` to `tool_use`, `content_filter` to `refusal` (read `stop_details.category`) | Refusals are new for code coming from Haiku 4.5; Haiku 5.5 has no server-side fallback. Check `stop_reason` before reading content | V (openai `finish_reason` literal), R (Stop Reasons; Structured Stop Details), M (Haiku 5.5: Safeguards) |
| 28 | `usage.prompt_tokens`, `usage.completion_tokens`, `usage.total_tokens`, `usage.prompt_tokens_details.cached_tokens` | `usage.input_tokens` (uncached remainder only), `usage.output_tokens` (includes thinking), `usage.cache_read_input_tokens`, `usage.cache_creation_input_tokens`. No `total_tokens` | Prompt size is `input_tokens + cache_read_input_tokens + cache_creation_input_tokens`; cost code that reads `prompt_tokens` raises `AttributeError` or, with `getattr(..., 0)`, silently reports zero | V (openai `CompletionUsage`), P (usage fields), R (Verifying Cache Hits) |
| 29 | Manual markdown fence stripping of JSON replies | Keep when prompting for JSON (row 11 a); do not remove it as dead code. With `output_config.format` the first text block is valid JSON and the stripping is unused | Native Haiku 4.5 fenced 549 of 606 ibn-llm replies; through OpenRouter 0 of 606. Haiku 5.5 and Sonnet 5.5 fenced none | T (Raw Schema comment), ibn-llm sweep `results/ibn-llm/sweep.md` |
| 30 | Token counts measured on Haiku 4.5 or an OpenAI tokenizer | Haiku 5.5 and Sonnet 5.5 use a newer tokenizer: about 30% more tokens for the same text than Haiku 4.5 / Sonnet 4.6. Count with `messages.count_tokens` for the target model | Budgets and `max_tokens` tuned on the old route can truncate | M (Haiku 5.5: The same text counts as about 30% more tokens; Sonnet 5: New tokenizer) |

## Stop-and-ask conditions

From the spec (sec. 7) plus the rows above:

- a parameter has no equivalent and behaviour depends on it: `n > 1` (row 8), logprobs or
  `logit_bias` (row 9). `seed` and the penalties are dropped and recorded (row 10);
- a JSON schema uses unsupported features and the call site needs `output_config.format`
  (row 11);
- a forced `tool_choice` targets Sonnet 5.5 or Opus 5.5 (row 15);
- no test covers a changed path, including scripts and probes.

`src/o2c/rules.py` encodes the first and last conditions as `stop` actions, and the others as
`assist`.

## Corrections to the spec's table (sec. 5)

- "Sonnet 5.6" does not exist; the current Sonnet is `claude-sonnet-5-5` (D correction 1).
- temperature/top_p: not "some models" for the targets here; non-default values fail on Haiku 5.5 and
  Sonnet 5.5, and the Python SDK 2.x cannot send them without `extra_body` (row 6).
- tool_choice forced: fails on Sonnet 5.5 but works on Haiku 5.5 (row 15, D correction 2).
- response_format: `json_object` has no direct target; it is not a rename to structured outputs (row 11).
