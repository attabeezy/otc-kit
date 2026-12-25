---
name: openai-to-claude
description: Move Python code that calls OpenAI-style chat completions (the openai SDK directly, through OpenRouter, or through LiteLLM) to the Claude Messages API with the anthropic SDK, one call site at a time, and measure behaviour before and after. Use when a Python repository imports openai or litellm, or builds an OpenAI client with a base_url, and the user wants to switch to Claude or to the native Anthropic API. Not for Claude-to-Claude model upgrades (hand those to the claude-api skill's migrate) or for OpenAI Agents SDK apps (see the Anthropic cookbook notebook claude_agent_sdk/04_migrating_from_openai_agents_sdk.ipynb).
---

# OpenAI-style calls to the Claude Messages API

Moves `chat.completions.create` calls to `anthropic` `messages.create`, and backs the change with
evidence. The mechanical edits are small; the risk is in what changes quietly. This skill finds
every call, makes the edits that have one right answer, stops where the spec says to, and measures
behaviour with arms that separate the code change from the model change.

Status: used on one real subject (ibn-llm: 3 call sites, 202 labelled inputs, 5 arms x 3 reps;
`case-studies/ibn-llm/`). It has not been compared with Claude Code working unaided; that baseline
is planned in `docs/UNAIDED_BASELINE_PLAN.md`.

## Workflow

1. **Scan.** Run `o2c scan <repo> --json scan.json`.
   - It lists every call site with file, line, model, parameters and the response fields read.
   - It also lists clients, with the provider inferred from `base_url`.
   - Separately, search scripts and docs for the old key name (for example `OPENROUTER_API_KEY`);
     the scanner does not find environment checks.
   - Treat `response_escapes` and low-confidence sites as places to read by hand.
2. **Baseline.** Before editing, capture the existing code on a fixed, labelled input set
   (`o2c.capture`; the record format is in `docs/RECORD_FORMAT.md`).
   - If no labelled set exists, build one, and record its provenance and licence.
   - Mark gold labels that fail the code's own schema, or that leak into the prompt. Report those
     items separately, not in the headline.
3. **Plan.** Run `o2c plan <repo> --out MIGRATION.md`. Every call site gets three kinds of action,
   each citing a row in `references/mapping.md`:
   - `auto`: one right answer (client, method, model ID, literal system message, dropped or renamed
     parameters, the text-block join, usage field names).
   - `assist`: judgement needed (`response_format`, tools, streaming, a dynamic model, LiteLLM, a
     response that leaves the function). You make these decisions with the mapping reference, and
     write each one into the plan.
   - `stop`: see "Stop and ask" below.

   Show the plan and wait for approval.
4. **Apply** on a branch, one call site per commit. `o2c plan --apply` writes the auto edits; it
   refuses to run on main or master, and on any file with a stop or an unconverted client. Then:
   - Make the assist decisions by hand.
   - Add `stop_reason` handling.
   - Update or add offline tests for each changed path, with a fake client that returns Messages
     API shapes (typed content blocks, `stop_reason`).
5. **Verify** with three arms:
   - old code, old route;
   - new code, same model (this isolates the code change);
   - new code, target model (this isolates the model change).

   Estimate the cost first, run 5 items, re-estimate from measured usage, then ask before the
   sweep. Report parse success, schema validity, correctness against labels, agreement,
   truncations, refusals, latency, tokens and cost (`o2c results`).
6. **Review and report.**
   - Hand-review every disagreement in a sample, and check evaluator verdicts against the target
     platform's documentation.
   - Say who reviewed (a person or an agent).
   - Report the diff, the results and every behaviour difference.

If the target is a newer Claude model than the one the old route used (for example Haiku 4.5 to
Haiku 5.5), do the provider move first on the same model. Then hand the model upgrade to the
claude-api skill's `migrate`, which owns Claude-to-Claude changes. The second step is still
measured with the third arm.

## Rules that break code if missed

- Read `response.content` blocks by `type`. A `thinking` block can come first on Claude Haiku 5.5
  and Sonnet 5.5; `content[0].text` then fails.
- `max_tokens` is required, and includes thinking on models that think by default. Re-size it, and
  set `output_config.effort` on models that support it (not Haiku 4.5).
- Drop `temperature`, `top_p` and `top_k` for Haiku 5.5 and Sonnet 5.5. The anthropic Python
  SDK 2.x does not accept them as arguments.
- `response_format={"type": "json_object"}` has no direct equivalent. Either keep prompt plus
  validation, or write a closed JSON schema for `output_config.format`. Open objects cannot be
  expressed.
- Keep markdown fence stripping when the code prompts for JSON.
  - Measured on ibn-llm with the same model (Haiku 4.5): through OpenRouter with `json_object`,
    0 of 606 replies were fenced; on the native API, 549 of 606 were.
  - Removing the stripping as dead code would have broken about 91% of calls.
- Forced `tool_choice` returns 400 on Sonnet 5.5. Use `auto`, `strict: true` and a prompt
  instruction.
- Map `finish_reason` to `stop_reason`. Handle `max_tokens` and `refusal` before parsing.
- Usage fields change names, and `input_tokens` excludes cached tokens. Haiku 5.5 and Sonnet 5.5
  count about 30% more tokens than Haiku 4.5 (measured on ibn-llm: 464 vs 345 input tokens for
  the same prompts).

## Stop and ask

- A parameter has no equivalent and behaviour depends on it: `n > 1`, `logprobs`,
  `top_logprobs`, `logit_bias`. `seed` and the penalties are dropped and recorded (mapping row 10).
- A JSON schema uses features structured outputs do not support, and the call needs one.
- A changed path has no test. This applies to scripts and probes too: add a test or get the
  owner's approval, and record which.
- Any live run over the agreed cap or over $2: show the measured per-call cost and the projection
  first.

## What this adds over the claude-api skill

The claude-api skill is the reference for the Claude API, and its `migrate` moves code between
Claude models. Its documentation says `migrate` does not activate for code that imports other AI
SDKs such as OpenAI. This skill covers that gap, and uses the claude-api skill as its source (every
mapping row cites it):

- Provider move, not model move: OpenAI SDK, OpenRouter and LiteLLM call sites to the `anthropic`
  SDK, with an ast scanner that finds the call sites (including ones a spec missed).
- Deterministic rules for the mechanical edits, with explicit assist and stop items, so a reviewer
  sees exactly which edits needed judgement.
- Parity evidence: capture and replay of the real code, arms that separate the code change from
  the model change, cost from measured usage, and a reviewed disagreement sample.
- Findings that only show up in measurement, such as the route changing the output shape (fences)
  and evaluator limits on the target platform.

## Reference

`references/mapping.md`: 31 rows, each with its source, plus stop-and-ask conditions and
corrections to the spec's table.
