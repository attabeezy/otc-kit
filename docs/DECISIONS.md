# Decisions and corrections

Dated decisions for this project, kept by the lead during the build. Facts below were checked on 2026-12-23 against the claude-api skill (model table cached 2026-11-03), the Agent SDK Python reference (code.claude.com/docs/en/agent-sdk/python), PyPI and the OpenRouter models API. How the work was organised is in [PROCESS.md](PROCESS.md); what happened when is in [BUILD_LOG.md](BUILD_LOG.md).

## Verified facts

| Fact | Value | Source |
| --- | --- | --- |
| Haiku 5.5 | `claude-haiku-5-5`, $0.10 in / $0.50 out per MTok (prompts up to 100K tokens; $0.50 / $2.50 above). Cache read $0.01 per MTok, 5-minute cache write 1.25x input | claude-api skill |
| Sonnet 5.5 | `claude-sonnet-5-5`, $2 / $10 per MTok, cache read $0.10 per MTok (not 0.1x input) | claude-api skill |
| Opus 5.5 | `claude-opus-5-5`, $4 / $20 per MTok. Not used | claude-api skill |
| Haiku 4.5 | `claude-haiku-4-5`, $1 / $5. On OpenRouter as `anthropic/claude-haiku-4.5` at the same price | claude-api skill, OpenRouter API |
| Agent SDK | `claude-agent-sdk` 0.2.204, Python >= 3.10 | PyPI |
| Anthropic SDK | `anthropic` 2.25.0, Python >= 3.10 | PyPI |
| ResultMessage fields | subtype, duration_ms, duration_api_ms, is_error, num_turns, session_id, stop_reason, total_cost_usd, usage, result, structured_output, model_usage, permission_denials, errors, api_error_status, uuid, terminal_reason | Agent SDK reference |
| ResultMessage.subtype | success, error_during_execution, error_max_turns, error_max_budget_usd, error_max_structured_output_retries | same |
| ClaudeAgentOptions | max_turns, max_budget_usd (a client-side cost estimate), model, system_prompt, allowed_tools, permission_mode, can_use_tool, hooks, mcp_servers, output_format | same |
| AssistantMessage | content, model, usage (per message), message_id (several messages from one turn share it), stop_reason | same |
| Custom tools | `@tool(name, description, input_schema)` with `create_sdk_mcp_server(name, version, tools)`; tool names `mcp__<server>__<tool>` | same |
| Minimum cacheable prefix | 512 tokens on Haiku 5.5 and Sonnet 5.5 | claude-api skill |

## API behaviour that shaped the code

- Haiku 5.5 and Sonnet 5.5 think by default. `thinking: {type: "disabled"}` returns a 400 on Sonnet 5.5 (use `{type: "between_tools"}` at effort high or below); on Haiku 5.5 it is accepted only at effort low, medium or high. Code reads content blocks by type, never `content[0].text`, and sizes `max_tokens` to leave room for thinking.
- Non-default `temperature`, `top_p` or `top_k` return a 400 on Haiku 5.5 and Sonnet 5.5. Assistant prefill returns a 400 on all current models. Forced `tool_choice` (`any` or `tool`) returns a 400 on Sonnet 5.5 and Opus 5.5 but is accepted on Haiku 5.5.
- Structured outputs use `output_config: {format: ...}` (`output_format` is deprecated) or `client.messages.parse()`; strict tools use `strict: true`.
- Agent SDK runs default to the Claude Code system prompt and built-in tools, which adds a large prefix to every run. Test agents here use a custom `system_prompt` string and only their own MCP tools, so cost per run stays small and the configuration is what the docs claim.

## Spec corrections

1. (spec sec. 5) "Sonnet 5.6" does not exist. The current Sonnet is Sonnet 5.5 (`claude-sonnet-5-5`), which thinks by default (see above). The ibn-llm `max_tokens` of 512 is a truncation risk once thinking is on.
2. (spec sec. 5) Sampling parameters, prefill and forced `tool_choice` behave as listed above; the migration rules and mapping table follow those facts.
3. (spec sec. 5) Native Haiku 4.5 and 5.5 models count about 1.36x as many input tokens for the same text as the OpenRouter route reports for Haiku 4.5 (measured in the pilot, 2026-12-23).
4. Folder and repository renamed from `openai-to-claude-kit` to `otc-kit` at the owner's request (2026-12-23). The spec keeps its original name ([SPEC.md](SPEC.md)).

## Overlap with existing Anthropic material

- The cookbook notebook `claude_agent_sdk/04_migrating_from_openai_agents_sdk.ipynb` covers the OpenAI Agents SDK, not chat completions. The README cites it and states the difference.

## Model and provider choices

- OpenAI source model for the vendor case, confirmed by the owner on 2026-12-23: `openai/gpt-4.1-nano` on OpenRouter ($0.10 / $0.40 per MTok). It supports `response_format` and tools and is not a reasoning model, so JSON mode behaves like the original code. Alternative considered: `openai/gpt-4o-mini` ($0.15 / $0.60). Confirmed with 5 calls in the pilot.
- Old-route baseline: `anthropic/claude-haiku-4.5` through OpenRouter. Native arms: `claude-haiku-4-5`, `claude-haiku-5-5`, and `claude-sonnet-5-5` for the final comparison.

## Decisions

- 2026-12-23: the subject, ibn-llm at f425ea5, is cloned outside the project and changed only on branches (`o2c/native-anthropic`, `o2c/test-openai-source-model`). The branches are exported as patches in `case-studies/ibn-llm/patches/` so the diff is reproducible without the clone. Intent data is NetIntent at 5d5a237 (MIT), with attribution.
- 2026-12-23: no exemption from the kit's stop rule for probe scripts. The rule stops the migration when a call site has no test.
- 2026-12-24: the owner approved the migration change to ibn-llm `src/verify_llm_access.py`, which the stop rule had flagged. The rule itself is unchanged; the docs say the stop fired and the owner approved the change.
- 2026-12-24: the owner approved the unaided Claude Code baseline (spec risk 2), with a hard stop of $2.09 so the project's Anthropic spend stays within $4.
- 2026-12-24: the 30-item disagreement review and the unaided checklist are scored by the builder agent, not a human, and labelled that way. The builder's own Floodlight `enqueue` verdicts were later found wrong (enqueue is OpenFlow 1.0 only, ibn-llm targets 1.3); the revisions are kept beside the earlier verdicts.
- 2026-12-24: live work frozen. An optional third unaided session with the kit installed in the subject was not run; it is listed as a limitation.
- 2026-12-25: release check found the unexplained 25% gap between Claude Code's reported cost and the list-price recomputation. Cause: the kit priced Sonnet 5.5 cache reads at 0.1x input ($0.20) instead of $0.10. Fixed with a per-model price and a test; Claude Code's figure was right.
