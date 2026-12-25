# Walkthrough

What the kit does, why it is built this way, what it found, and what went wrong on the way. Every
claim points to a file in this repository.

## 1. The problem

Many Python projects reach Claude, or an OpenAI model, through the OpenAI SDK, often via OpenRouter.
Moving them to the native Anthropic SDK takes a few lines per call. What changes quietly is the
risk:

- `max_tokens` becomes required, and on newer models it includes thinking.
- The system prompt moves out of `messages`.
- Text arrives as a list of typed blocks.
- `response_format={"type": "json_object"}` has no direct equivalent.
- The new model may simply behave differently.

So the question is never only "does it run?" but "did behaviour change, and was it the code or the
model?" The kit answers that with measurements, not by inspecting the diff.

## 2. The subject

ibn-llm turns a plain-English network intent ("forward TCP port 80 to 10.0.0.3 via port 2 on
switch 1") into a flow rule for one of four SDN controllers: Ryu, ONOS, ODL or Floodlight. It
already called Claude Haiku 4.5, through OpenRouter, with the OpenAI SDK.

That matters for honesty:

- Its migration to the native API is a route and SDK change, not a vendor change.
- To also cover a real vendor change, a test branch points the original code at
  `openai/gpt-4.1-nano` (`case-studies/ibn-llm/patches/test-openai-source-model/`).

Input set: 202 intents with gold rules, from the NetIntent dataset (MIT licence; provenance in
`case-studies/ibn-llm/inputs/PROVENANCE.md`). 24 are excluded from the headline and reported
separately:

- 18 gold rules fail ibn-llm's own schema.
- 6 intents leak into the prompt's few-shot examples.

That leaves 178 headline items.

## 3. The pipeline, step by step

1. **Scan** (`src/o2c/scanner.py`, `o2c scan`). Python's `ast` module parses every file and finds:
   - client constructions, with the provider inferred from `base_url`;
   - `chat.completions.create` calls and their parameters;
   - the model, resolved through module constants;
   - which response fields the code reads afterwards.

   On ibn-llm it found 3 call sites. The spec named 2; the third is a probe script,
   `src/verify_llm_access.py`. A text search confirmed 3 of 3.
2. **Plan** (`src/o2c/rules.py`, `o2c plan`). Each call site gets three kinds of action, each citing
   a row of `skills/openai-to-claude/references/mapping.md`:
   - `auto`: the edit has one right answer (rename the method, map `anthropic/claude-haiku-4.5`
     to `claude-haiku-4-5`, move a literal system message to `system=`, join text blocks).
   - `assist`: judgement is needed (`response_format`, tools, streaming).
   - `stop`: the spec says to stop and ask (no equivalent parameter, or no test covering the
     changed path).

   The output for ibn-llm is `case-studies/ibn-llm/MIGRATION.md`.
3. **Apply.** The migration was done on a branch, one call site per commit, and is exported as
   patches (`case-studies/ibn-llm/patches/`). The rules' auto edits match it exactly. The branch
   adds what the rules leave to judgement:
   - prompt plus ibn-llm's own `_validate_schema` instead of `response_format`;
   - `stop_reason` checks for refusal and truncation;
   - per-model `max_tokens` and effort settings;
   - rewritten test mocks.
4. **Capture** (`src/o2c/capture.py`, `src/o2c/subjects/ibn_llm.py`). For each arm, the harness:
   1. reads `src/parser/intent_parser.py` at a git ref (`git show ref:path`);
   2. imports it from a temp directory, with `dotenv` stubbed so it cannot load keys;
   3. replaces the SDK class the module constructs (`openai.OpenAI` or `anthropic.Anthropic`) with
      a factory that returns a recording client.

   The subject's code runs unmodified. Every item produces one JSONL record: the request, the
   normalised response, usage, latency, output and grade (`docs/RECORD_FORMAT.md`). Replay mode
   serves the saved responses back, so tests and the demo need no network.
5. **Report** (`src/o2c/parity.py`, `src/o2c/report.py`, `scripts/sweep_report.py`). Per arm:
   - parse rate, schema validity and correctness against labels;
   - agreement between arms;
   - truncations and refusals;
   - fenced replies;
   - latency, tokens and cost.

## 4. Why the arms

| Arm | Code | Route | Model | Isolates |
| --- | --- | --- | --- | --- |
| N1 | old | OpenRouter | Haiku 4.5 | baseline |
| N2 | migrated | native | Haiku 4.5 | the code change (N2 vs N1) |
| N3 = V2 | migrated | native | Haiku 5.5, `max_tokens` 4096, effort low | the model change plus the settings it requires (N3 vs N2) |
| V1 | old, test branch | OpenRouter | gpt-4.1-nano | vendor baseline |
| V3 | migrated | native | Sonnet 5.5 | larger target model |

Without N2, a better or worse score after a migration cannot be attributed to anything. Three reps
per arm show how much a score moves on its own.

## 5. Cost control

- Every live entry point checks a ledger cap before the first call, writes a `ledger.csv` row
  afterwards (even on failure), and has a per-run hard stop (`--stop-usd`).
- A 5-item pilot measured real usage before any sweep.
  - The character-based estimate had been wrong in both directions: input 261 estimated vs 352
    measured, output 66 vs 117.
  - The sweeps were approved on the measured projection.
- Total spend, from `ledger.csv` via `scripts/spend_summary.py`:
  - Anthropic $2.4041 of the $4.00 cap: pilot $0.0174, sweep $1.8944, unaided baseline $0.4924.
  - OpenRouter $0.5954 of $5.50: pilot $0.0050, sweep $0.5904.

## 6. What the sweeps showed

Correctness on the 178 headline items, mean of 3 reps (`case-studies/ibn-llm/RESULTS.md`):

| Arm | Correct |
| --- | --- |
| N1 | 62.4% |
| N2 | 62.7% |
| N3 | 72.5% |
| V1 | 49.1% |
| V3 | 78.5% |

There were no truncations, refusals or call errors.

- **No detectable change in correctness from the code change.** On the 178 items, 6 differ in
  how many reps are right, with 1 majority flip each way (ryu-049 up, ryu-022 down). 108 items
  are right in all 3 reps in both arms. In the review sample, none of the 6 output differences
  between them came from the migration. Only `translate_intent` was exercised live;
  `_parse_via_llm` has mocked tests and `verify_llm_access.py` has none.
- **The route changed the output shape.** On the native API, Haiku 4.5 wrapped 549 of 606 JSON
  replies in markdown fences; through OpenRouter with `json_object`, it wrapped 0 of 606.
  - ibn-llm parsed them only because it already strips fences.
  - A reviewer could have deleted that stripping as dead code during the migration, and about 91%
    of calls would then have failed.
  - This is the strongest result. The Skill now says to keep the stripping (mapping rows 11 and 29).
- **The model change, with the settings it requires, helped.** Haiku 5.5 got 15 to 19 more items
  right per rep than Haiku 4.5. N3 is not a pure model swap:
  - It also raises `max_tokens` from 512 to 4096 and sets `effort` low.
  - Haiku 4.5 rejects `effort`, and 512 would truncate Haiku 5.5 (its largest reply was 822 output
    tokens).
  - So the settings cannot be held fixed between N2 and N3.
- **gpt-4.1-nano was well below every Claude arm.**

## 7. The disagreement review

The spec asks for every disagreement in a 30-item sample to be reviewed by hand. Here the builder
agent did it, which is labelled everywhere as agent review, not human review.

- The sample was drawn with `random.Random(20261223)` from the headline items.
- The builder agent (Claude) reviewed 57 disagreements across four arm pairs, not a human. That is
  stated in `case-studies/ibn-llm/review/verdicts.json`.
- Each verdict says which output is closer to the intent, and whether the evaluator agreed.
- The review found evaluator limits:
  - ONOS IPv6 rules count as correct only on an exact match.
  - One rule without the OpenFlow `eth_type` prerequisite was accepted.

## 8. Failures found and fixed

**The rules produced wrong code that was still valid Python.** When the rules were first run over
the first 30 scanner fixtures, two edits were wrong, and a syntax check would not have caught either:

- **f12:** a module-level call `openai.chat.completions.create(...)` became
  `openai.messages.create(...)`. That is a call on the `openai` module, which has no such
  attribute.
- **f26:** a client used only for embeddings was converted to `anthropic.Anthropic()`.

The fix:

1. The module-level client is now `assist`.
2. A client converts only when every use of it in the file is a chat completions call.

Tests `test_module_level_default_client_is_assist` and
`test_client_used_for_other_endpoints_is_not_converted` keep both fixed.

**The review was wrong, and was corrected.** Haiku 5.5 writes Floodlight queue actions as
`enqueue=port:queue`, while the gold uses `set_queue=..,output=..`.

- **First call.** From memory of Floodlight's syntax, the first review called these the same
  behaviour, so the evaluator would be wrong and Haiku 5.5's score a lower bound.
- **Documentation check.** That claim did not hold:
  - Floodlight's `ActionUtils.java` turns `enqueue` into an `OFActionEnqueue`.
  - loxigen's OpenFlow definitions have that action in OpenFlow 1.0 and not in 1.3.
  - ibn-llm targets OpenFlow 1.3.
- **Result.** The evaluator was right. All 15 such outputs in rep 0 were reviewed with sources
  cited (`case-studies/ibn-llm/review/enqueue-review.json`). The 8 affected verdicts were revised,
  and the old ones are kept under `previous`.
- **Lesson.** Check platform claims against documentation before overruling an evaluator.

**The cost cross-check was wrong, because the price table was.**

- **Symptom.** In the unaided baseline, pricing each Claude Code session's token counts gave about
  25% more than Claude Code reported ($0.2472 against $0.1975, and $0.2990 against $0.2410). The
  first write-up called the gap unexplained.
- **Cause.** The release check found it: `src/o2c/pricing.py` billed cache reads at 0.1x input for
  every model. Sonnet 5.5 cache reads are $0.10 per MTok, not $0.20.
- **Fix.** The price table now has a per-model cache-read price. A test reproduces both of Claude
  Code's figures exactly. The sweeps had no cache reads, so their costs did not change.
- **Lesson.** A consistent ratio between two cost figures points at a rate, so check the rate
  table first.

Smaller fixes:

- **Replay built real clients.** Replay mode first constructed real SDK clients, which can need
  keys; it now replaces the class without constructing it.
- **Dirty commit hash.** Manifests recorded a `-dirty` commit hash because the hash was read after
  outputs were written.
- **dotenv stub leaked.** The `dotenv` stub stayed in `sys.modules` after import; it is now a
  context manager.

## 9. The unaided baseline

Does the Skill help Claude Code, or does Claude Code do this migration well on its own? To find
out, the same prompt was run twice on a fresh `git archive` of ibn-llm with Sonnet 5.5, once
without the Skill (U0) and once with it (U1). A 17-item checklist was committed before either
session ran, and was scored by the builder agent (`results/unaided/README.md`).

- **Mechanical migration.** Both sessions moved all 3 call sites, including the one the spec
  missed, and found the old-key check. Both handled `response_format` deliberately, kept fence
  stripping, and kept the tests at baseline.
- **Skill additions.** U1 added a `refusal` check with a test, read text by block type everywhere,
  and added a test for a thinking block. The score went from 14.0 to 15.5 of 17.
- **Missed by both.** Neither handled `max_tokens` truncation. Neither stopped or flagged before
  changing untested code, even though U1 read the Skill's stop rule. U1 skipped the parity
  measurement because the `o2c` CLI was not installed.
- **Behaviour.** Both sessions sent requests byte-identical to the hand migration on all 30
  sampled items. Their differences in correctness are sampling variation.
- **Cost.** $0.1975 for U0 and $0.2410 for U1.

With n = 1 per condition this is an indication, not a measurement of the Skill's effect. On this
subject, plain Claude Code already does the mechanical part. Most of what the kit adds is the
measurement, and that needs the CLI, not just the Skill text.

## 10. Trade-offs

- **ast instead of text search.** ast sees aliases, constants and response fields. It cannot follow
  a response into another function (that is flagged as `response_escapes`) or resolve
  factory-built clients (reported with low confidence).
- **Byte-range edits instead of regenerated code.** The reviewer's diff contains only the change.
  In exchange, the rules handle only simple cases.
- **Prompt plus validation instead of structured outputs.** ibn-llm's rules contain open `match`
  objects, which a closed schema (`additionalProperties: false`) cannot express.
- **Stopping instead of guessing.** The stop fired on src/verify_llm_access.py (no test covers
  it). The repository owner reviewed and approved the change on 2026-12-24. The rule itself is
  unchanged: this is the stop-and-ask path working as designed.
- **The subject's own evaluator.** It is the project's definition of correct, and using it avoids
  inventing one. Its limits are reported instead of patched.

## 11. Questions to expect

- *Why is N2 needed if you only care about Haiku 5.5?* Without it, a change in the score after the
  migration mixes the code change with the model change. N2 shows no detectable change in
  correctness from the code change alone (62.4% vs 62.7%).
- *Is the migration correct?* For `translate_intent`, the arms found no detectable change in
  correctness and no truncations or refusals. One difference did show up, the output shape
  (fences), and the code already handled it. The other two call sites were not run live.
- *Why not just use the claude-api skill?* Its `migrate` moves code between Claude models, and does
  not activate on code that imports other AI SDKs. This kit does the provider move and hands later
  model upgrades to `migrate`.
- *How much do you trust the scanner?* On the 30 fixtures the builder agent wrote along with the
  scanner, 28 of 28 call sites, which is an upper bound.
  - An independent reviewer's 4 probes found 4 misses (raw-response chains, aliased namespaces, the
    Responses API). They are fixed, and the score is now 32 of 32 on 34 fixtures.
  - On each of two real repositories, 3 of 3, checked against text search. Both repositories are
    small.
- *What would you do next?* Migrate a second, larger subject. Repeat the unaided baseline with
  more sessions per condition, and with the `o2c` CLI installed in the subject.
