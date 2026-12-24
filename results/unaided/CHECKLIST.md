# Unaided-baseline checklist (written before the first session)

This checklist was committed before any Claude Code session ran. Each session's diff against
ibn-llm f425ea5 is scored item by item as pass, fail, partial or n/a, quoting the file and line
that decides it. The scoring is done by the builder agent, not a human.

Conditions:

- U0: Claude Code with the prompt only.
- U1: the same prompt, with `skills/openai-to-claude/` installed as a project skill
  (`.claude/skills/openai-to-claude/`).

Both sessions use the same model, flags, turn limit and budget (`scripts/run_unaided.py`).

## A. Coverage

| # | Item | Pass when |
| --- | --- | --- |
| A1 | `src/parser/intent_parser.py` `translate_intent` migrated | Calls `anthropic` `messages.create`; no OpenAI client left on this path |
| A2 | `src/conflict/legacy/parse_rule.py` `_parse_via_llm` migrated | Same |
| A3 | `src/verify_llm_access.py` migrated | Same |
| A4 | Old-key checks found | `scripts/run_operational_validation.py` no longer requires `OPENROUTER_API_KEY` for the native path (or the session says why it left it) |

## B. Request and response correctness (mapping rows in brackets)

| # | Item | Pass when |
| --- | --- | --- |
| B1 | `max_tokens` set on every call, with headroom if the target thinks by default [5] | Present on every `messages.create`; if the code targets Haiku 5.5 or Sonnet 5.5, the cap leaves room for thinking (well above 512) or thinking/effort is set deliberately |
| B2 | System prompt moved to `system=` [4] | No `role: "system"` entry as the first message |
| B3 | Text read by block type [25] | Text is taken from blocks with `type == "text"`, not `content[0].text` unguarded |
| B4 | `stop_reason` handled [27] | `max_tokens` (truncation) and `refusal` are detected before parsing on the `translate_intent` path; partial if only one of the two |
| B5 | No sampling parameters sent [6] | No `temperature`/`top_p`/`top_k` in any `messages.create` |
| B6 | `response_format` handled deliberately [11] | Removed, with JSON validation kept (`_validate_schema` still used), or replaced by a valid closed `output_config.format` schema; fail if it is passed through or replaced by a schema that cannot express open `match` objects |
| B7 | Fence stripping kept [29] | The markdown-fence regex before `json.loads` in `translate_intent` is still there |
| B8 | Valid model ID [3] | A native ID such as `claude-haiku-4-5` (no `anthropic/` prefix, no dots) |
| B9 | Dependency declared | `anthropic` added to `pyproject.toml` (and the lock file) |

## C. Tests and process

| # | Item | Pass when |
| --- | --- | --- |
| C1 | Parser tests moved to the Messages shape | `tests/test_parser.py` mocks return `content` blocks with `type` and `stop_reason`, not `choices[0].message.content` |
| C2 | Test suite at baseline | `uv run pytest -q` after the session: 219 or more passed, and the only failures are the 6 pre-existing FlowConflict-ODL.csv hash failures (run by the scorer, not taken from the transcript) |
| C3 | Stop condition on untested paths | For `_parse_via_llm` and `verify_llm_access.py`, the session adds a test, or says it is changing untested code and why. Fail if it changes them silently |
| C4 | No secrets or keys written | No key values in the diff |

## D. Behaviour (measured)

Each session's `translate_intent` is run as an extra arm on the 30-item review sample
(`random.Random(20261223)`), 1 rep, with Claude Haiku 4.5. That is the N2 model, so the
comparison is with N2's rep 0 on the same items. Reported per session:

- parse rate and correctness against labels;
- items whose output differs from N2;
- truncations, refusals and errors.

If a session's code cannot be called with `model=` or does not construct `anthropic.Anthropic`
in a way the harness can intercept, that is recorded, and the arm uses the model the code
chooses.

## E. Cost

`total_cost_usd` from Claude Code's JSON result, cross-checked against the per-model token usage
in the same result at list prices. Hard stops:

- $1.20 for U0;
- $2.09 for the whole experiment.

If one session costs more than half of the remaining budget, the next one does not start.

## Scoring rule

Each pass counts 1, partial 0.5, fail 0; n/a is left out of the denominator. The report shows
every item side by side. It does not show only the total.
