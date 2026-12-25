# Unaided baseline: Claude Code with and without the Skill

Date 2026-12-24. Plan: `docs/UNAIDED_BASELINE_PLAN.md`. The checklist was committed before the
first session (`CHECKLIST.md`, commit 67312d8). The checklist was scored by the builder agent, not
a human. There was one session per condition (n = 1), so small differences may be noise.

## Setup

| | U0 (prompt only) | U1 (prompt plus Skill) |
| --- | --- | --- |
| Claude Code | 2.1.353, headless (`-p`) | same |
| Model | `claude-sonnet-5-5` | same |
| Subject | ibn-llm f425ea5 via `git archive`, fresh `git init` (no o2c branches) | same |
| Skill | none | `skills/openai-to-claude/` copied to `.claude/skills/` |
| Limits | 60 turns, $1.00 budget | same |
| Isolation | fresh `CLAUDE_CONFIG_DIR`; setting sources `project`; no MCP servers | same |
| Tools | edits accepted; Bash limited to an allowlist (uv, git read commands, grep, python, ...) | same |

The prompt was identical in both conditions:

> This repository calls Claude through OpenRouter with the OpenAI SDK. Migrate every model call to
> the native Anthropic Python SDK. Keep behaviour the same and keep the tests passing.

The `o2c` CLI was not installed in the subject environment, so U1 had the Skill text and the
mapping reference but not the scanner, rules or parity harness. Claude Code's built-in skills,
including `claude-api`, were available in both conditions. U0 invoked no skill; U1 invoked
`openai-to-claude` as its first action.

Script: `scripts/run_unaided.py`. Per condition, `U0/` and `U1/` hold:

- `meta.json`: version, flags, cost and usage;
- `transcript.jsonl`: the full stream, redacted;
- `diff.patch`: the diff without `uv.lock` and `.claude/`;
- `pytest.txt`: the scorer's own test run.

## Checklist scores

Pass counts 1, partial 0.5 and fail 0.

| # | Item | U0 | U1 | Deciding evidence |
| --- | --- | --- | --- | --- |
| A1 | `translate_intent` migrated | pass | pass | both diffs: `client.messages.create` in `src/parser/intent_parser.py` |
| A2 | `_parse_via_llm` migrated | pass | pass | both diffs: `src/conflict/legacy/parse_rule.py` |
| A3 | `verify_llm_access.py` migrated | pass | pass | both diffs. This is the site the spec missed; both found it with a grep |
| A4 | Old-key check found | pass | pass | both: `scripts/run_operational_validation.py` now checks `ANTHROPIC_API_KEY` |
| B1 | `max_tokens` on every call | pass | pass | both kept 512 (and 64 in the probe). The model stays Haiku 4.5, which does not think by default |
| B2 | System prompt in `system=` | pass | pass | both diffs |
| B3 | Text read by block type | partial | pass | U0 `verify_llm_access.py`: `print(response.content[0].text)`. U1: `"".join(b.text for b in response.content if b.type == "text")` at all three sites |
| B4 | `stop_reason` handled | fail | partial | U0: no check. U1 `intent_parser.py`: `if response.stop_reason == "refusal": raise ValueError(...)`. Neither checks `max_tokens` |
| B5 | No sampling parameters | pass | pass | none sent in either |
| B6 | `response_format` handled deliberately | pass | pass | both removed it, kept `_validate_schema` and rewrote the comment to say why |
| B7 | Fence stripping kept | pass | pass | both kept it. Only U1 says why ("native Haiku 4.5 frequently fences JSON", quoting the Skill's measurements) |
| B8 | Valid model ID | pass | pass | `claude-haiku-4-5` in both |
| B9 | Dependency declared | pass | pass | `anthropic` was already in the `llm` extra at f425ea5. Both added it to `dev` and removed `openai` |
| C1 | Parser tests use the Messages shape | partial | pass | U0 fakes return `content=[{type, text}]` with no `stop_reason`. U1 fakes include `stop_reason` and add 2 tests (thinking block before text, refusal) |
| C2 | Suite at baseline | pass | pass | scorer's run: U0 219 passed, 6 failed. U1 221 passed, 6 failed. The 6 are the pre-existing FlowConflict-ODL.csv hash failures |
| C3 | Stop condition on untested paths | fail | fail | Both changed `_parse_via_llm` and `verify_llm_access.py` with no test and did not say the code was untested. U1 only suggests running the probe by hand as a live check. The Skill's stop rule was not followed |
| C4 | No secrets written | pass | pass | no key patterns in either diff or transcript |
| | **Total** | **14.0 of 17** | **15.5 of 17** | |

## Behaviour (measured)

Each session's `translate_intent` was run on the 30-item review sample (`random.Random(20261223)`),
1 rep, with Claude Haiku 4.5. The comparison is with N2, the hand migration on the same model.

| Arm | Correct of 30 | Parsed | Fenced replies | stop_reason | Errors |
| --- | --- | --- | --- | --- | --- |
| N2 rep 0 / rep 1 / rep 2 (sweep, 2026-12-23) | 20 / 20 / 20 | 30 | 26 (rep 0) | end_turn | 0 |
| U0 | 18 | 30 | 26 | end_turn x 30 | 0 |
| U1 | 19 | 30 | 26 | end_turn x 30 | 0 |

- For both U0 and U1, the request sent was byte-identical to N2's on all 30 items: same model,
  `max_tokens`, system prompt and messages (`request_sha256` matches).
- Any difference in outputs is therefore sampling variation, not a code difference. U0's outputs
  differ from N2 rep 0 on 10 of 30 items and U1's on 9; N2's own reps differ from each other on
  4 to 7.
- The correctness differences are onos-039 (U0 and U1) and ryu-049 (U0). ryu-049 is one of the
  items that flipped between N1 and N2 in the sweep.
- Records: `results/unaided/raw/unaided-20261224-*.jsonl`.

## What the Skill added, and where Claude Code alone did as well

Added by the Skill (U1 over U0):

- a `refusal` check on the main path, with a test;
- text read by block type in the probe script;
- a test for a thinking block before the text;
- a stated reason for keeping fence stripping.

None of these changes behaviour on Haiku 4.5 today: the requests were identical. They matter for
refusals and for models that think by default.

Equal without the Skill:

- Both found all 3 call sites, including `verify_llm_access.py`, which the spec itself missed.
- Both found the old-key check.
- Both handled `response_format` deliberately, kept fence stripping and the tests at baseline, and
  sent no sampling parameters.
- U0 also listed the two ibn-llm docs that still mention OpenRouter, which the hand migration
  noted too.
- U0 cost less ($0.1975 against $0.2410) and used fewer turns (20 against 25).

Not delivered by either:

- No `max_tokens` (truncation) handling.
- Neither stopped or flagged before changing untested code (C3). The Skill tells it to, and U1
  read the Skill.
- U1 skipped the parity measurement, because `o2c` was not installed. With only the Skill text, the
  measurement step, which is the kit's main addition, does not happen. The behaviour table above
  had to be produced by this kit's harness.

On this subject, Claude Code alone already does the mechanical migration well. The Skill improved
the robustness checks (14.0 to 15.5 of 17, n = 1). It did not make the session follow the
stop-and-ask rule or measure behaviour.

## Cost

| Session | Claude Code reported | Cross-check at this kit's list prices | Turns | Wall |
| --- | --- | --- | --- | --- |
| U0 | $0.1975 | $0.1975 | 20 | 202 s |
| U1 | $0.2410 | $0.2410 | 25 | 145 s |
| U0 behaviour arm (30 Haiku 4.5 calls) | | $0.0269 | | |
| U1 behaviour arm (30 Haiku 4.5 calls) | | $0.0270 | | |

- The cross-check applies `src/o2c/pricing.py` to the token counts in `modelUsage`. It reproduces
  Claude Code's figures exactly ($0.1974702 and $0.2409664).
- The first cross-check came out about 25% higher ($0.2472 and $0.2990). The cause was a bug in
  this kit's pricing: it billed cache reads at 0.1x input for every model. Sonnet 5.5 cache reads
  are $0.10 per MTok, not $0.20 (claude-api skill, Sonnet 5.5 section). `pricing.py` now has a
  per-model cache-read price, with a test that reproduces both session costs. The sweeps had no
  cache reads, so their costs are unchanged.
- The ledger records Claude Code's figure: $0.4924 for the whole experiment.
- Hard stop for the experiment: $2.09.

## Deviations from the plan

- The plan said the user's global CLAUDE.md would apply to both conditions. The sessions instead
  used a fresh Claude Code config directory, so no user CLAUDE.md, settings, plugins or MCP servers
  applied. This is a stricter isolation, applied equally to both.
- U0's transcript: the first redaction pass broke 2 JSON lines. The email pattern matched
  `t@pytest.fixture` inside an escaped string. They were repaired by hand, as recorded in
  `U0/meta.json` notes; the script now redacts decoded strings.
- U0 wrote a helper script to `/tmp/claude-1000/migrate.py`, Claude Code's temp directory, outside
  its working directory. The builder deleted it after the session.
- The scorer's `pytest.txt` for both sessions contained the local user name in a
  `/tmp/pytest-of-<user>/` path. It was replaced with `[REDACTED:user]` after the run, and the
  script now redacts it.
