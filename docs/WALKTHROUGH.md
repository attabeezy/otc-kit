# Walkthrough (draft)

What the kit does, why it is built this way, and one failure found and fixed. Every claim points to
a file in this repository.

## The problem

Code that calls Claude through OpenRouter with the OpenAI SDK, or calls an OpenAI model, can be
moved to the native Anthropic SDK. The edits are short. The risk is in what they change quietly:
`max_tokens` becomes required, the system prompt moves, text arrives as typed blocks, and
`response_format` has no direct equivalent. The new model may also behave differently. The kit
makes the migration and then shows, on real inputs, whether behaviour changed and why.

## Pipeline

1. Scan (`src/o2c/scanner.py`). Python's `ast` module finds:
   - client construction, and the provider from `base_url`;
   - `chat.completions.create` calls and their parameters;
   - the model (literal, module constant or dynamic);
   - which response fields the code reads.

   On ibn-llm it found 3 call sites. The spec named 2: the third is a probe script.
2. Plan (`src/o2c/rules.py`, `o2c plan`). Every call site gets actions of three kinds:
   - `auto`: a mechanical edit with one right answer;
   - `assist`: needs judgement;
   - `stop`: a stop-and-ask condition from the spec.

   Every action cites a row in `skills/openai-to-claude/references/mapping.md`.
   `case-studies/ibn-llm/MIGRATION.md` is the output for ibn-llm.
3. Apply. The auto edits can be applied with `--apply`. The judgement calls are made by Claude with
   the Skill, or by a person. For ibn-llm the migration is on a branch in the clone, exported as
   patches in `case-studies/ibn-llm/patches/`.
4. Capture and verify (`src/o2c/capture.py`, `src/o2c/subjects/ibn_llm.py`).
   - The harness loads the subject's own module at a git ref and swaps the SDK client class it
     builds for a recording client.
   - The subject's code is not modified to be measured.
   - Every call becomes one JSONL record (`docs/RECORD_FORMAT.md`), which can be replayed offline.
5. Report (`src/o2c/parity.py`, `src/o2c/report.py`, `o2c results`):
   - parse rate, schema validity and correctness against labels;
   - agreement with the baseline;
   - truncation and refusals;
   - latency, tokens and cost.

## Design decisions and trade-offs

- **Arms separate the code change from the model change.**
  - N1 is old code on the old route.
  - N2 is new code with the same model (Haiku 4.5), so any difference is caused by the migration.
  - N3 is new code with the new model, so any difference from N2 is caused by the model.
  - The vendor case (gpt-4.1-nano to Haiku 5.5 and Sonnet 5.5) uses the same harness.
- **ast instead of text search.** ast sees aliases, module constants and response fields.
  - It cannot see a response that is passed into another function; the scanner flags this as
    `response_escapes`.
  - It cannot resolve clients returned by factories; these are reported with low confidence.
- **Rules edit byte ranges, not regenerated code.** Untouched lines keep their formatting and
  comments, so the diff a reviewer reads contains only the change. The cost is that the rules
  cover only the simple cases; everything else becomes `assist`.
- **Stop rather than guess.** A call site with no test that mentions its function is a stop. That
  fired on ibn-llm's probe script and on its legacy fallback; the stop stays as written.
- **`response_format=json_object` kept as prompt plus validation.** Structured outputs need a
  closed schema, and ibn-llm's flow rules have open `match` objects. The migrated code keeps
  ibn-llm's own `_validate_schema`.
- **Costs from recorded usage.** OpenRouter's reported cost is used where present; elsewhere,
  tokens are multiplied by the published price. Each live run writes a ledger row, even when it
  fails part way. Each sweep was priced from a 5-item pilot first.

## What the sweeps showed

In the 5-item pilot, native Haiku 4.5 wrapped 5 of 5 JSON replies in markdown fences; in the full
sweep it fenced 549 of 606, against 0 of 606 through OpenRouter. The same model through OpenRouter
with `json_object` returned bare JSON. ibn-llm still parsed them only because it already strips
fences. So the route changed the output shape, and the "defensive" fence stripping is load-bearing.
The Skill now says not to remove it (mapping rows 11 and 29).

The arms then separated the two changes:

- **Code change (N1 to N2).** Correctness was unchanged: 62.4% vs 62.7% on the 178 headline items,
  mean of 3 reps.
- **Model change (N2 to N3, Haiku 5.5).** Correctness went up to 72.5%.
- **Evaluator limits found in the review.** The review of disagreements found two limits in
  ibn-llm's evaluator: Floodlight `enqueue` and ONOS IPv6. Haiku 5.5's score is therefore a lower
  bound (`case-studies/ibn-llm/RESULTS.md`).

## A failure found and fixed

When the rules were first run over the 30 scanner fixtures, two edits were wrong. Both outputs
were valid Python, so a syntax check would not have caught them.

- **f12:** a module-level call `openai.chat.completions.create(...)` was rewritten to
  `openai.messages.create(...)`. That is a call on the `openai` module, which has no such
  attribute.
- **f26:** a client used only for `embeddings` and legacy `completions` was converted to
  `anthropic.Anthropic()`, which would break both.

The fix had two parts:

1. The rules now treat the module-level default client as `assist`.
2. A client is converted only when every use of it in the file is a chat completions call.

Tests `test_module_level_default_client_is_assist` and
`test_client_used_for_other_endpoints_is_not_converted` keep both cases fixed.

Other fixes, for the record:

- **Replay constructed real clients.** Replay mode first constructed real SDK clients, which can
  need keys. It now replaces the class without constructing it (`replace_client`).
- **Dirty commit hash.** The manifest recorded a `-dirty` commit hash because the hash was read
  after outputs were written. It is now read at start.

## Limitations

- The scanner fixtures and the scanner were written by the same author, so the fixture score is an
  upper bound.
- One real subject with 3 call sites. LiteLLM is only scanned, not migrated.
- The disagreement review was done by the builder agent, not a human.
