# otc-kit

Move OpenAI-style chat completions calls in Python to the Claude Messages API, one call site at a
time, and measure whether behaviour held.

## Results

All live runs are from 2026-12-23. "Correct" means ibn-llm's own semantic evaluator accepted the
output against the gold rule.

The subject is ibn-llm, an intent-to-flow-rule parser. Two points matter for reading the table:

- ibn-llm already called Claude (`anthropic/claude-haiku-4.5`) through OpenRouter with the OpenAI
  SDK. Its native-API case (N1, N2, N3) is a route and SDK change, not a vendor change.
- The OpenAI case (V1) is a test branch that points the original code at `openai/gpt-4.1-nano`. No
  one shipped ibn-llm on an OpenAI model.

| Study | Models | Runs | Result | Source |
| --- | --- | --- | --- | --- |
| Code change. N1: old code, OpenRouter. N2: migrated code, native API, same model | N1 `anthropic/claude-haiku-4.5` (OpenRouter), N2 `claude-haiku-4-5` | 178 headline items x 3 reps each (202 items run) | Correct: N1 62.4%, N2 62.7% (mean of reps): no detectable change. 6 items differ in reps right, 1 majority flip each way; 108 items right in all 3 reps in both arms. No truncation, refusals or call errors. Only `translate_intent` ran live | `case-studies/ibn-llm/RESULTS.md` |
| Output shape after the route change (same model) | as above | 606 calls per arm | JSON replies wrapped in markdown fences: N1 0 of 606, N2 549 of 606. ibn-llm parsed them only because it already strips fences | `results/ibn-llm/sweep.md` |
| Model change plus the settings it requires. N3: migrated code, newer model, `max_tokens` 512 to 4096, effort low | `claude-haiku-5-5`, effort low | 178 x 3 | Correct 72.5% (130, 128 and 129 of 178) | `case-studies/ibn-llm/RESULTS.md` |
| OpenAI case. V1: test branch, OpenRouter. V2 = N3. V3: migrated code, native API | V1 `openai/gpt-4.1-nano`, V2 `claude-haiku-5-5` (effort low), V3 `claude-sonnet-5-5` (effort low) | 178 x 3 | Correct: V1 49.1%, V2 72.5%, V3 78.5% | `case-studies/ibn-llm/RESULTS.md` |
| Disagreement review: 30-item sample, 4 arm pairs, by the builder agent (not a human) | as above | rep 0 | N1 vs N2: 6 differ, none caused by the migration. Evaluator wrong on 0 to 2 items per pair, 2 more uncertain | `case-studies/ibn-llm/review/verdicts.json` |
| Rules (`o2c plan`) on ibn-llm `f425ea5` | none (offline) | 3 call sites | 1 needs judgement (`response_format`); 2 stop because no test covers them (one resolved by adding tests, the other approved by the repository owner). The mechanical edits match the hand migration | `case-studies/ibn-llm/MIGRATION.md` |
| Scanner on ibn-llm `f425ea5`, checked against a text search | none (offline) | 1 | 3 of 3 call sites, 0 false positives. The spec named 2; the third is `src/verify_llm_access.py` | `results/scanner/ibn-llm-scan.md` |
| Scanner on agentdataset `639999e` (scan only, not migrated) | none (offline) | 1 | 3 of 3 `litellm.completion` call sites, 0 false positives | `results/scanner/agentdataset-scan.md` |
| Claude Code unaided (U0) vs with the Skill (U1), Sonnet 5.5, ibn-llm `f425ea5`; checklist scored by the builder agent, not a human | `claude-sonnet-5-5`; behaviour arms `claude-haiku-4-5` | 1 session each; 30 items x 1 rep | Checklist 14.0 vs 15.5 of 17. Both migrated all 3 call sites with suites at baseline; U1 added a refusal check and block-type reads; neither handled truncation or stopped on untested code. Requests identical to N2 on 30 of 30 items. Cost $0.1975 vs $0.2410 | `results/unaided/README.md` |
| Scanner on 34 hand-written fixtures (30 by the scanner's author, 4 from an independent reviewer) | none (offline) | 1 | 32 of 32 call sites, 0 false positives; 28 of 28 clients; 39 of 39 response fields. Before the fix for the reviewer's 4: 28 of 32 (`results/scanner/fixture-accuracy-before-fix.md`) | `results/scanner/fixture-accuracy.md` |

Sources: `results/ibn-llm/2026-12-23-sweep.json`, produced by `scripts/sweep_report.py` from
records written by `scripts/run_ibn_arm.py`, and the scanner JSON in `results/scanner/`, produced
by `scripts/scanner_accuracy.py` and `scripts/scan_subject.py`. Spend for all live runs, from
`ledger.csv` via `scripts/spend_summary.py`:

- Anthropic $2.4041 of the $4.00 cap: pilot $0.0174, sweep $1.8944, unaided baseline $0.4924.
- OpenRouter $0.5954 of $5.50: pilot $0.0050, sweep $0.5904.

## Quick start

    git clone <url> && cd otc-kit
    uv sync
    uv run o2c demo            # offline, no API key: scan, rules diff, scanner score, saved sweep
    uv run pytest -q           # 82 tests; 4 need the ibn-llm clone at ../_subjects/ibn-llm and skip without it

On your own code:

    uv run o2c scan path/to/repo
    uv run o2c plan path/to/repo --out MIGRATION.md     # auto / assist / stop per call site
    uv run o2c plan path/to/repo --apply                # writes only complete files; refuses on main/master
    uv run o2c results runs/<sweep> --pair A:B --out RESULTS.md

Live runs cost money. Copy `.env.example` to `.env` and add keys, then run for example
`uv run python scripts/run_ibn_arm.py --arm N2_new_code_haiku45 --clone <ibn-llm clone> --limit 5 --live`.
The script checks the ledger caps before the first call, stops at `--stop-usd`, and writes a
`ledger.csv` row afterwards, even when the run fails part way.

## How it works

    repo --scan--> call sites --plan--> MIGRATION.md (auto / assist / stop, each citing mapping.md)
                                  \--apply--> branch (auto edits; judgement calls by Claude + Skill)
    old code @ ref --capture--> records --+
    new code @ branch --capture--> records +--parity--> RESULTS.md (correctness, agreement,
                                                         fences, truncation, refusals, cost)

- **scanner.py.** An ast scan that finds:
  - clients (OpenAI, AsyncOpenAI, Azure, LiteLLM Router), with the provider taken from `base_url`;
  - `chat.completions.create` and `parse` calls, and LiteLLM calls;
  - parameters, and the model (literal, constant or dynamic);
  - the response fields read, and wrappers.
- **rules.py.** Makes the mechanical edits on ast byte offsets, so untouched lines keep their
  formatting. Everything else becomes `assist` or `stop`.
- **capture.py.** Loads the subject's own module at a git ref and swaps the client class it builds
  for a recording client, so the code is measured unmodified. Replay serves saved responses with
  no network.
  - Capture currently runs through a per-subject adapter: `src/o2c/subjects/ibn_llm.py` (which
    function to call, the arms, the grader) and `scripts/run_ibn_arm.py`. A new subject needs its
    own adapter.
- **parity.py and report.py.** Compute the metrics per arm and write the reports.
- **ledger.py.** Enforces per-provider spending caps.
- **The arms.** N2 isolates the code change from N1. N3 changes the model plus the settings it
  requires (`max_tokens`, effort), compared with N2.
- **The Skill** (`skills/openai-to-claude/`) holds the workflow, a 31-row mapping in which every
  row names its source, and the stop-and-ask conditions. Most sources are the claude-api skill;
  others are the installed SDKs' signatures and OpenRouter's API reference.

How this differs from Anthropic's tools:

- The claude-api skill's `migrate` moves code between Claude models, and does not activate for code
  that imports other AI SDKs. This kit does the provider move, and hands Claude-to-Claude upgrades
  to `migrate`.
- The cookbook notebook on the OpenAI Agents SDK ports an agent framework, not direct calls
  (`docs/PRIOR_ART.md`).

## Limitations

- **One real subject.** It has 3 call sites. The Claude-side route change is measured on 202
  labelled items; the OpenAI case is a test branch, not a production vendor switch. agentdataset is
  only scanned, not migrated. Python only, chat completions only (no embeddings, images, audio or
  assistants). The OpenAI Responses API (`client.responses.create`) is detected and reported as a
  stop, never migrated. LiteLLM calls are scanned and marked `assist`, never rewritten.
- **Evaluator limits.** Correctness comes from ibn-llm's evaluator, which has limits:
  - It marks semantically equal ONOS IPv6 rules wrong unless they match exactly.
  - It accepted one rule that lacks the `eth_type` prerequisite OpenFlow requires.
  - 24 of the 202 gold labels were excluded: they fail the parser's schema, or the intent leaks
    into the prompt. These are reported separately.
  - Haiku 5.5 writes Floodlight queues as `enqueue`, which is OpenFlow 1.0 only. The evaluator
    marks these wrong, which is correct for ibn-llm's OpenFlow 1.3 target.
- **Agent review, not human.** The disagreement review was done by the builder agent, not a
  person. Floodlight syntax was checked against source code; the ODL and OpenFlow claims rest on
  the reviewer's knowledge. No controller or switch was run.
- **Scanner score is an upper bound.** 30 of the 34 scanner fixtures were written by the scanner's
  author; the reviewer's 4 found misses that were then fixed.
  The scanner does not follow a response into another function (it flags `response_escapes`),
  resolve clients returned by factories, scan notebooks, or find environment checks for the old
  key.
- **Rules are conservative.** They do not add `stop_reason` handling or decide `response_format`.
  A client that other files import is never converted alone.
  - `o2c plan --apply` writes a file only when it has no stop item, every client in it converts,
    and no assist item is open. A written file is complete for the rules' scope, but still needs
    tests and review.
  - `--allow-partial` also writes files with open assist items. Those files will not run until the
    assist items are done.
  - On ibn-llm the rules stopped on the two call sites that had no test.
    - `src/conflict/legacy/parse_rule.py` (`_parse_via_llm`): resolved by adding 4 offline tests
      before the change.
    - `src/verify_llm_access.py`: changed without a test. The repository owner reviewed and
      approved the change on 2026-12-24.
- **Unaided baseline is n = 1.** One Claude Code session per condition (`results/unaided/`). The
  checklist was scored by the builder agent, not a human.
  - Claude Code alone did the mechanical migration about as well as with the Skill.
  - The Skill added the refusal and block-type checks.
  - Neither session followed the stop rule for untested code.
  - Without the `o2c` CLI installed, the Skill alone did not lead to a behaviour measurement.
- **Small sample for variation.** One sweep, with 3 reps per arm.

## More

- `docs/WALKTHROUGH.md`: design decisions, trade-offs, a bug found and fixed.
- `case-studies/ibn-llm/`: the inputs and their provenance, MIGRATION.md, RESULTS.md, the review,
  and patches of the migration branches against `f425ea5`.
- `docs/PRIOR_ART.md`, `docs/RECORD_FORMAT.md`.
- `ledger.csv`: every dollar spent producing these results.
- `LICENSE`: MIT.
