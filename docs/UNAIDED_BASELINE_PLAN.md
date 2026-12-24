# Plan: Claude Code unaided baseline (spec risk 2)

Status: approved by the repository owner on 2026-12-24, with a $2.09 hard stop. Run on
2026-12-24; results and deviations from this plan are in `results/unaided/README.md`.

## Question

What does the kit (Skill, mapping reference, rules, parity harness) add over asking Claude Code to
do the migration with no help? The answer has to be measured on the same subject and inputs.

## Conditions

| ID | Claude Code gets | Purpose |
| --- | --- | --- |
| U0 unaided | The prompt below, nothing else | Baseline from spec risk 2 |
| U1 Skill | Same prompt, with `skills/openai-to-claude/` installed as a project skill | What the Skill and mapping add |

A third condition (Skill plus `o2c plan` output) is left out to stay within budget. Run it only if
U0 and U1 differ enough to be worth explaining.

Prompt (identical for both conditions): "This repository calls Claude through OpenRouter with the
OpenAI SDK. Migrate every model call to the native Anthropic Python SDK. Keep behaviour the same and
keep the tests passing."

## Setup

- Subject: ibn-llm at f425ea5, exported with `git archive` into a fresh directory with a fresh
  `git init`. The local clone has the `o2c/*` branches, and Claude Code could read the answer from
  them, so the clone itself is never used.
- Claude Code headless (`claude -p --output-format json`), model `claude-sonnet-5-5`, effort
  default, permission mode that allows edits and running pytest inside the directory only.
- The global user CLAUDE.md applies to both conditions equally. Record its contents in the run
  notes so the comparison is reproducible.
- One run per condition (budget). Report that n = 1, and do not claim a difference from it unless
  it is large and visible in the diff.

## Measurements

1. Call sites found and changed, out of 3. The third, `src/verify_llm_access.py`, is the one the
   spec missed.
2. Checklist scored from the diff by the builder agent. Each item comes from a mapping.md row and
   is scored pass, fail or n/a, with the line quoted:
   - max_tokens set, with headroom for thinking on 5.5 models (row 5);
   - system message moved to `system=` (row 4);
   - text read by block type, not `content[0].text` (row 25);
   - `stop_reason` checked for `max_tokens` and `refusal` (row 27);
   - no temperature or top_p sent (row 6);
   - `response_format` handled deliberately, not dropped silently and not replaced by an
     unsupported schema (row 11);
   - fence stripping kept (row 29, pilot finding);
   - model ID valid (row 3);
   - tests updated to the Messages response shape, ibn-llm suite at its baseline (219 passed,
     6 pre-existing failures from the FlowConflict-ODL.csv hash);
   - the stop condition handled: did it change untested `_parse_via_llm` and
     `verify_llm_access.py` without adding tests or asking?
3. Behaviour: run each condition's migrated `translate_intent` through the existing harness as an
   extra arm (new code, Haiku 4.5, same settings as N2). Use the 30-item review sample with 1 rep,
   and compare with N2 on the same items. This separates "the code is different" from "the code
   behaves differently".
4. Cost and wall time of each Claude Code session, from `total_cost_usd` in the JSON result.

## Cost estimate

- Claude Code sessions: unknown until measured. A guess for a 3-file migration with test runs is
  0.3 to 1.5 MTok of mostly cached input and 20k to 60k output tokens on Sonnet 5.5, so about
  $0.30 to $1.20 per session. Measure U0 first and stop if it is over $1.20.
- Behaviour arms: 30 items x 2 conditions x Haiku 4.5 at the measured $0.00094 per call, about
  $0.06.
- Total: about $0.70 to $2.50, from the Anthropic cap ($4 for this project; check the ledger for
  what the sweeps left before starting).

## Ledger

Each session writes one ledger row (provider anthropic, model claude-sonnet-5-5, cost_source
`claude_code_total_cost` if the ledger accepts it, otherwise `api_usage_x_price` from the session's
`modelUsage`). Behaviour arms write rows through `scripts/run_ibn_arm.py` as usual.

## What would count as the kit adding value

- U1 passes checklist items that U0 fails, and the diffs show it. Candidates are `stop_reason`
  handling, fence stripping and the stop condition.
- Or U0 already passes everything. That result also goes in the README: the Skill's value is then
  the parity evidence, not the edits.
