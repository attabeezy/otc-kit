# Build log

Dated history of this project, condensed from the lead's coordination board. Test counts were checked by the lead before each push. Spend figures come from `ledger.csv`. Commit IDs are current (see "Reading the commit history" in [PROCESS.md](PROCESS.md)).

## 2026-12-23: setup and first build

- Skeleton committed (a4cdafe) with a passing test. Repository created private.
- Subjects cloned outside the project: ibn-llm at f425ea5 (the case study) and agentdataset at 639999e (scanner test).
- Offline build: scanner, capture, parity, rules. 28 tests passed.
- Findings in the subject: ibn-llm has 3 model call sites, not 2 (`verify_llm_access.py`); 18 gold rules fail the parser's own `FLOW_SCHEMAS`; the few-shot prompt leaks Ryu gold rows; the intent data is NetIntent at 5d5a237 (MIT).

## 2026-12-23: pilot

- 5 items x 5 arms: Anthropic $0.0174, OpenRouter $0.0050. Every arm parsed 5 of 5; correct 4 of 5, except Haiku 5.5 at 5 of 5.
- Behaviour difference found: native Haiku 4.5 wraps JSON in markdown fences, while the same model through OpenRouter's `json_object` mode returns bare JSON. ibn-llm's fence stripping hides it.
- Native models count about 1.36x the input tokens of the OpenRouter route for the same text.
- rules.py and report.py built; patches exported with the author replaced by a placeholder. 71 tests passed. Pushed 237271f.
- Released: N1, V1, N2, N3 at 202 items x 3 and V3 (Sonnet) at 178 x 3. Expected Anthropic $1.94, OpenRouter $0.61.

## 2026-12-23: sweeps

- All arms complete. Headline correctness on 178 items, mean of 3 reps: N1 62.4%, N2 62.7% (the code change is within noise), N3 Haiku 5.5 72.5%, V1 gpt-4.1-nano 49.1%, V3 Sonnet 5.5 78.5%.
- Fence finding at scale: native Haiku 4.5 fenced 549 of 606 replies; OpenRouter `json_object` fenced 0 of 606.
- 30-item disagreement review recorded as builder-agent verdicts. Evaluator limits found (Floodlight `enqueue`, ONOS IPv6).
- Spend: Anthropic $1.9118, OpenRouter $0.5954. Pushed 4f6abb0.
- Correction by the builder: its own Floodlight `enqueue` verdicts were wrong (OpenFlow 1.0 only; ibn-llm targets 1.3), so the evaluator was right. N3 headline stays at 130 of 178 for rep 0; 144 of 178 under OpenFlow 1.0 is reported as a sensitivity only.
- Skill, README and WALKTHROUGH written; clean clone 67 passed plus 4 skipped without the subject. Pushed 538d315.

## 2026-12-24: first review (at 538d315)

- Fine: every headline count, fence count and cost recomputed from raw and matching; replay reproduces 1,818 outputs and grades; patches apply and match the branches; arms byte-identical in prompts and inputs; no secrets; NetIntent licence and attribution present.
- High findings: `--apply` broke clients shared across files; the `developer` role and `metadata` passed as automatic but return a 400.
- Medium: `--apply` wrote files with open assist items; the test-coverage gate was too loose; the scanner missed `with_raw_response`, aliased chains and the Responses API; N3 is not a model-only change (max_tokens and effort change too); some correctness claims were too strong.
- Low: wording and counts, internal process text in tracked docs, no LICENSE, undocumented regeneration.
- All 12 fixed with tests: scanner 32 of 32 including 4 fixtures from the reviewer; MIT LICENSE added.

## 2026-12-24: unaided baseline

- Approved by the owner with a hard stop of $2.09. Claude Code 2.1.353, `claude-sonnet-5-5`, one session per condition: checklist U0 14.0 of 17, U1 (with the Skill) 15.5 of 17, scored by the builder agent. The Skill added refusal handling and block-type reading. Neither session handled `max_tokens` truncation or stopped before changing untested code. On 30 items: U0 18, U1 19, N2 20 correct (sampling noise).
- Spend $0.4924 by Claude Code's reported cost. 82 tests passed. Pushed e7edd2a. Live work frozen.

## 2026-12-25: release check

- Pass: clean clone from GitHub (78 passed, 4 skipped without the subject), every number recomputed from raw, offline regeneration byte-exact, secrets clean.
- Fixed after the check: README spend left out the unaided runs (now generated from the ledger: Anthropic $2.4041); the 25% cost gap was the kit's own pricing bug (Sonnet 5.5 cache reads priced at $0.20 instead of $0.10), fixed with a test that reproduces Claude Code's figures exactly; README now says the builder agent scored the checklist; the before-fix scanner result restored to `results/`; source claims narrowed; em dashes and a stale walkthrough fixed; a local username redacted from two pytest logs. 83 tests passed. Pushed e9b67a0.
- History rewritten to remove the username and the owner's first name from old files, force-pushed, and the repository made public.

## Final spend

Anthropic $2.4041 of a $4 cap (pilot $0.0174, sweep $1.8944, unaided baseline $0.4924). OpenRouter $0.5954 of a $5.50 cap.
