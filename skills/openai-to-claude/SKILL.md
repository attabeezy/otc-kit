---
name: openai-to-claude
description: Move Python code that calls OpenAI-style chat completions (the openai SDK directly, through OpenRouter, or through LiteLLM) to the Claude Messages API with the anthropic SDK, one call site at a time, and measure behaviour before and after. Use when a Python repository imports openai or litellm, or builds an OpenAI client with a base_url, and the user wants to switch to Claude or to the native Anthropic API. Not for Claude-to-Claude model upgrades (use the claude-api skill's migrate) or for OpenAI Agents SDK apps (see the Anthropic cookbook notebook claude_agent_sdk/04_migrating_from_openai_agents_sdk.ipynb).
---

# OpenAI-style calls to the Claude Messages API (draft)

Status: draft. Not yet evaluated with test prompts.

## Workflow

1. Scan. Run `o2c scan <repo> --json scan.json`. List every call site with file, line, model,
   parameters and response fields read. Also search for the old key name (for example
   `OPENROUTER_API_KEY`) in scripts and docs; the scanner does not find environment checks.
2. Baseline. Before editing, capture the existing code on a fixed, labelled input set
   (`o2c.capture`, record format in `docs/RECORD_FORMAT.md`). If no labelled set exists, build one
   and record its provenance and licence.
3. Plan. For each call site write the proposed change and its risk, using
   `references/mapping.md`. Show the plan and wait for approval.
4. Apply on a branch, one call site per commit. Update or add offline tests for each changed path,
   with a fake client that returns Messages API shapes (typed content blocks, `stop_reason`).
5. Verify with arms that separate the code change from the model change: old code and route; new
   code with the same model; new code with the target model. Report parse success, schema validity,
   correctness against labels, agreement, truncations, refusals, latency, tokens and cost.
6. Report the diff, the results table and every behaviour difference found.

## Rules that break code if missed

- Read `response.content` blocks by `type`; a `thinking` block can come first on Claude Haiku 5.5 and
  Sonnet 5.5.
- `max_tokens` is required and includes thinking on models that think by default. Re-size it, and
  set `output_config.effort` on models that support it (not Haiku 4.5).
- Drop `temperature`, `top_p`, `top_k` for Haiku 5.5 and Sonnet 5.5; the anthropic Python SDK 2.x
  does not accept them as arguments.
- `response_format={"type": "json_object"}` has no direct equivalent. Either keep prompt-plus-validate
  or write a closed JSON schema for `output_config.format`.
- Forced `tool_choice` returns a 400 on Sonnet 5.5; use `auto`, `strict: true` and a prompt
  instruction.
- Map `finish_reason` to `stop_reason`, and handle `max_tokens` and `refusal` before parsing.
- Usage fields change names; `input_tokens` excludes cached tokens.

## Stop and ask

- A parameter has no equivalent (`n > 1`, `logprobs`, `logit_bias`, `seed`).
- Behaviour depends on logprobs or multiple choices.
- A JSON schema uses features structured outputs do not support and the call needs one.
- A changed path has no test.
- Any live run: estimate its cost first, run 5 items, measure, then ask before a larger sweep.

## Reference

`references/mapping.md`: 30 rows, each with its source.
