# Case study: ibn-llm

ibn-llm already calls Claude (Haiku 4.5) through OpenRouter with the OpenAI SDK. Moving it to the
native Anthropic API is a change of route, not of vendor. The vendor change (OpenAI to Claude) is
tested on a branch configured for the test, where the intent parser points at an OpenAI model on
OpenRouter. That branch is not how ibn-llm was built.

Subject: clone of ibn-llm at `f425ea5`, worked on in branches only.

## 1. Scan

Command: `uv run python scripts/scan_subject.py ibn-llm <clone>`. Output:
`results/scanner/ibn-llm-scan.md`.

| File:line | API | Model | Params | Fields read |
| --- | --- | --- | --- | --- |
| src/parser/intent_parser.py:336 | chat.completions.create | anthropic/claude-haiku-4.5 (module constant) | model, max_tokens=512, messages (system + user), response_format json_object | choices[0].message.content |
| src/conflict/legacy/parse_rule.py:284 | chat.completions.create | anthropic/claude-haiku-4.5 | model, max_tokens=512, messages (system + user) | choices[0].message.content |
| src/verify_llm_access.py:12 | chat.completions.create | anthropic/claude-haiku-4.5 | model, max_tokens=64, messages | choices[0].message.content |

All three clients are `openai.OpenAI(base_url="https://openrouter.ai/api/v1")`, classified
`provider=openrouter`.

Cross-check against a text search (`grep -rn -E "chat\.completions|OpenAI\(|litellm|completion\("`
over the clone, excluding `.venv`): the same three call sites and three clients, and only mock
references in `tests/test_parser.py` (attribute access on a `MagicMock`, not calls), which the scanner
correctly does not report. Found 3 of 3, no false positives.

Finding: the spec names two call sites. The scanner found a third, `src/verify_llm_access.py`, a
connectivity check script. It is in scope for the migration (it would fail once
`OPENROUTER_API_KEY` is gone).

Not scanned: notebooks (`.ipynb`). `scripts/run_operational_validation.py` reaches the model only
through `translate_intent`, so it is not a call site.

The agentdataset clone (`639999e`) was scanned the same way (`results/scanner/agentdataset-scan.md`):
3 `litellm.completion` call sites, all with a dynamic model; the same text search finds the same
three. Two pass the response to a helper (`_record_completion`), so fields read inside that helper
are not attributed to the call site (the scan marks `response_escapes`).

## 2. Input set

202 labelled intents from IBNBench Intent2Flow (MIT, via the NetIntent repository), 178 in the
headline set. Provenance, licence, scoring rule and three label problems found while building it:
`inputs/PROVENANCE.md`.

## 3. Arms

Defined in `src/o2c/subjects/ibn_llm.py` (`ARMS`). Each arm runs `translate_intent` as it is at a
git ref of the clone; the runner imports that file at that ref, so no branch checkout is needed.

| Arm | Case | ibn-llm ref | Code | Provider | Model | What it isolates |
| --- | --- | --- | --- | --- | --- | --- |
| V1_openai_source | vendor | o2c/test-openai-source-model | old (OpenAI SDK) | OpenRouter | openai/gpt-4.1-nano | OpenAI-source baseline, on a branch configured for the test |
| V2_haiku55_native | vendor | o2c/native-anthropic | new (Messages API) | Anthropic | claude-haiku-5-5 | Vendor change to Claude Haiku |
| V3_sonnet55_native | vendor | o2c/native-anthropic | new | Anthropic | claude-sonnet-5-5 | Vendor change to Claude Sonnet |
| N1_old_route_haiku45 | native | master | old | OpenRouter | anthropic/claude-haiku-4.5 | Baseline: old code, old route |
| N2_new_code_haiku45 | native | o2c/native-anthropic | new | Anthropic | claude-haiku-4-5 | Code and route change only (N1 vs N2) |
| N3_new_code_haiku55 | native | o2c/native-anthropic | new | Anthropic | claude-haiku-5-5, max_tokens 4096, effort low | Model change plus the settings it requires (N2 vs N3) |

V2 and N3 have the same configuration; they are run once and the records are used in both
comparisons. Headline metric: correctness against labels (`inputs/PROVENANCE.md`). Also: parse
success, schema validity, exact agreement with the baseline, truncation and refusal counts, latency,
tokens and cost per item (`src/o2c/parity.py`). Plan: 3 repetitions per arm, every disagreement in a
30-item sample reviewed by the builder agent (not a human).

Status: 5-item pilot (section 6) and full parity sweeps run on 2026-12-23; results in `RESULTS.md`. All code paths are
also exercised offline with fake clients and replay (`tests/test_ibn_subject.py`).

## 4. Migrated code

Branch `o2c/native-anthropic` in the clone, one call site per commit:

| Commit | Call site | Change |
| --- | --- | --- |
| a7e85a1 | src/parser/intent_parser.py `translate_intent` | `anthropic.Anthropic().messages.create`; system prompt moved to `system=`; text read from `text` blocks; `ValueError` on `stop_reason` refusal or max_tokens; optional `model` argument; per-model `max_tokens`/effort table; `response_format` dropped (see below); tests moved to the Anthropic response shape plus 6 new tests |
| 38d5a10 | src/conflict/legacy/parse_rule.py `_parse_via_llm` | Same changes. The fallback had no tests; 4 offline tests added before calling the change done |
| d458e65 | src/verify_llm_access.py; scripts/run_operational_validation.py | Probe uses the native API; the operational script checked `OPENROUTER_API_KEY` and now checks `ANTHROPIC_API_KEY` |

Tests (offline, `uv run --no-sync python -m pytest -q -p no:cacheprovider` in the clone):

| Ref | Passed | Failed |
| --- | --- | --- |
| master (f425ea5) | 219 | 6 |
| o2c/native-anthropic (d458e65) | 229 | 6 |

The same 6 tests fail on both refs, before any change: `data/ibnbench/FlowConflict-ODL.csv` as
committed in `f425ea5` does not match the frozen SHA-256 that ibn-llm's research runner checks. This
is unrelated to the LLM code and was left alone.

After the migration the scanner finds no OpenAI-style call sites on the branch
(`results/scanner/ibn-llm-native-branch-scan.md`).

Decisions in the migration:

- `response_format={"type": "json_object"}` has no schema-free equivalent. `output_config.format`
  needs a closed schema (every object `additionalProperties: false`), and the parser's
  `FLOW_SCHEMAS` have open `match` objects whose keys vary per intent. A naive conversion would allow
  only `match: {}`. The migrated code keeps the original contract instead: the prompt asks for JSON
  only and `_validate_schema` checks it. Whether OpenRouter honoured `json_object` on the Anthropic
  route was never documented, so the old route may not have had a JSON guarantee either. A
  structured-output variant with an enumerated `match` schema is a possible follow-up, measured as
  its own arm.
- Default model stays Haiku 4.5 (`claude-haiku-4-5`), so the migration is a route change. The model
  upgrade is a separate, measured step (N2 vs N3).
- Truncation and refusal now raise their own `ValueError` messages instead of surfacing as
  "non-JSON output". Both still count as parse failures; the kit reads `stop_reason` from the
  records either way.

Rules versus the hand migration. `case-studies/ibn-llm/MIGRATION.md` is what `o2c plan` (the
deterministic rules) proposes for f425ea5. It agrees with the branch on every mechanical edit:
client, method, model ID, system message, and text-block join. It stops on two call sites that no
test covers. The branch resolved those by adding `tests/test_legacy_llm_fallback.py` for
`_parse_via_llm`. For `verify_llm_access.py` the stop fired, and the branch changed it without a
test. The repository owner reviewed and approved the change on 2026-12-24. (MIGRATION.md, Notes).
The rules leave `response_format` to judgement, and the branch chose prompt plus
`_validate_schema` (section 4). The branch also adds things the rules do not: per-model
`max_tokens`/effort settings, a `model` argument, `stop_reason` checks for refusal and
truncation, rewritten mocks in `tests/test_parser.py`, and the `anthropic` dependency.

## 5. Cost estimate (character-based, before the pilot) and proposed settings

This section is the offline estimate written before any live call; section 6 replaces it with
measured figures. Estimate only, from character counts: tokens = characters / 4, times 1.3 for Haiku 5.5 and Sonnet
5.5 (newer tokenizer, about 30% more tokens per the claude-api skill). Output is the gold answer's
length; thinking is unknown offline, so three scenarios: low (no thinking), mid (+300 thinking
tokens per call on the models that think by default), high (every call uses its full `max_tokens`,
an upper bound). Prices: Haiku 5.5 $0.10/$0.50, Sonnet 5.5 $2/$10, Haiku 4.5 $1/$5 (native and on
OpenRouter), openai/gpt-4.1-nano $0.10/$0.40 per MTok. Full table: `cost-estimate-table.md`; data
and script: `COST_ESTIMATE.json`, `scripts/estimate_ibn_cost.py`.

Mean prompt size is about 255 tokens per call (system prompt, two few-shot examples, the intent).

| Arm | Provider | Pilot, 5 calls, high bound | Full: 202 items x 3 reps, mid | Full, high bound |
| --- | --- | --- | --- | --- |
| V1 gpt-4.1-nano | OpenRouter | $0.0011 | $0.03 | $0.14 |
| N1 Haiku 4.5 old route | OpenRouter | $0.014 | $0.34 | $1.71 |
| N2 Haiku 4.5 native | Anthropic | $0.014 | $0.34 | $1.71 |
| N3 = V2 Haiku 5.5 | Anthropic | $0.010 | $0.68 | $6.31 |
| V3 Sonnet 5.5 | Anthropic | $0.21 | $2.71 | $25.22 |

Max tokens and thinking. Haiku 4.5 does not think unless asked, so the original `max_tokens=512`
fits a flow rule (the longest gold answer is about 160 tokens by the character estimate). Haiku 5.5 and Sonnet 5.5 think by
default, thinking counts toward `max_tokens`, and 512 can end a response after a thinking block with
no text. Proposed settings, in the migrated code's `MODEL_SETTINGS`: `max_tokens=4096` and
`output_config={"effort": "low"}` for both 5.5 models; no `thinking` parameter (never send `disabled`); Haiku 4.5 keeps 512 and gets no effort parameter (it rejects it). Confirm with the
pilot: if truncations appear at 4096, raise the cap; if thinking stays short, the cap does not cost
anything (billing is on tokens used).

The run plan that followed from this estimate is superseded by section 6.

## 6. Live pilot (measured)

Sweep `ibn-pilot-20261223`: 5 headline items (ryu-005, onos-015, odl-025, floodlight-035, onos-045,
one or two per controller), 1 run per arm, settings as proposed above. Spend: Anthropic $0.0174,
OpenRouter $0.0050 (`ledger.csv`). Full table: `results/ibn-llm/pilot.md`; data
`results/ibn-llm/2026-12-23-pilot.json`; redacted records `results/ibn-llm/raw/`.

| Arm | Parse | Correct | Truncated | Refusals | Mean in / out tokens | Cost per call |
| --- | --- | --- | --- | --- | --- | --- |
| N1 old route, Haiku 4.5 | 5 of 5 | 4 of 5 | 0 | 0 | 352 / 117 | $0.000937 |
| N2 native, Haiku 4.5 | 5 of 5 | 4 of 5 | 0 | 0 | 352 / 117 | $0.000938 |
| N3 = V2 native, Haiku 5.5 | 5 of 5 | 5 of 5 | 0 | 0 | 478 / 199 | $0.000147 |
| V1 gpt-4.1-nano via OpenRouter | 5 of 5 | 4 of 5 | 0 | 0 | 323 / 96 | $0.000071 |
| V3 native, Sonnet 5.5 | 5 of 5 | 4 of 5 | 0 | 0 | 478 / 144 | $0.002396 |

Five items show cost and failure modes; they do not rank the arms. The item four arms missed,
onos-015 (UDP to a queue), is answered with different ONOS queue encodings, which the evaluator
cannot map (`SCHEMA_ERROR` from the semantic evaluator, not the parser's schema).

What the pilot found:

1. Behaviour difference after the migration: native Haiku 4.5 (N2) wrapped all 5 replies in
   markdown code fences; through OpenRouter with `response_format={"type": "json_object"}` (N1) none
   of the 5 were fenced. The parsed outputs still parse because ibn-llm's fence-stripping regex,
   which looked defensive, now does real work. Why the OpenRouter route returned bare JSON is not
   documented; a plausible cause is that OpenRouter acts on `json_object` for Anthropic models, but
   this was not tested. The migration keeps the stripping, and mapping rows 11 and 29 now say so. Haiku 5.5 and Sonnet 5.5
   did not fence.
2. No truncation at `max_tokens=4096` with effort low. Haiku 5.5 returned a thinking block on 2 of 5
   replies (largest reply 374 output tokens); Sonnet 5.5 on none (largest 227). The 512 cap from the
   original code would have held on this sample, but the margin on Haiku 5.5 is small enough that
   4096 stays the proposal.
3. Token counts: Haiku 5.5 and Sonnet 5.5 counted 1.36 times as many input tokens as Haiku 4.5 for
   the same prompts (478 vs 352), close to the documented "about 30%". The old route through
   OpenRouter reported the same token counts as the native API for Haiku 4.5.
4. The character estimate was off in both directions on these items: input 261 estimated vs 352
   measured (chars / 4 undercounts JSON-heavy prompts), output 66 vs 117 (model output has spaces;
   gold rules are compact), and thinking much shorter than the 300-token mid assumption.

### Proposed sweeps (measured mean cost per call x calls; in brackets, the most expensive pilot call x calls)

| Arm | Provider | 202 items x 3 reps | 178 headline x 3 | 178 headline x 1 |
| --- | --- | --- | --- | --- |
| N1 old route, Haiku 4.5 | OpenRouter | $0.57 ($0.78) | $0.50 ($0.69) | $0.17 ($0.23) |
| V1 gpt-4.1-nano | OpenRouter | $0.04 ($0.05) | $0.04 ($0.05) | $0.01 ($0.02) |
| N2 native, Haiku 4.5 | Anthropic | $0.57 ($0.79) | $0.50 ($0.69) | $0.17 ($0.23) |
| N3 = V2 native, Haiku 5.5 | Anthropic | $0.09 ($0.15) | $0.08 ($0.13) | $0.03 ($0.04) |
| V3 native, Sonnet 5.5 | Anthropic | $1.45 ($2.05) | $1.28 ($1.81) | $0.43 ($0.60) |

Proposal for approval:

- N1, V1, N2, N3 on all 202 items x 3 reps: OpenRouter $0.61 (bracket $0.83; caps $1.50 old route,
  $3 OpenAI), Anthropic $0.66 (bracket $0.94).
- V3 Sonnet 5.5 on the 178 headline items x 3 reps: $1.28 (bracket $1.81), a single sweep under $2.
  The full 202 x 3 would be $1.45 mean but up to $2.05, so it needs approval under the
  ask-above-$2 rule.
- Anthropic total for the proposal $1.94 (bracket $2.75) of the $4 cap.

## 7. Parity sweeps (measured)

Sweep `ibn-sweep-20261223`. N1, N2, N3 and V1 ran on 202 items x 3 reps; V3 on the 178 headline
items x 3 reps. Spend: Anthropic $1.894 and OpenRouter $0.590, against the hard stops of $1.00
(N2 + N3), $1.80 (V3) and $1.00 (OpenRouter); no stop fired. Headline results, the fence finding
and the disagreement review are in `RESULTS.md`.

## 8. Licences and reproduction

- This kit is MIT-licensed (`LICENSE`).
- The input set comes from NetIntent (MIT, `inputs/LICENSE-NetIntent`).
- ibn-llm itself has no licence file at f425ea5. The patches in `patches/` and the records in
  `results/ibn-llm/raw/` reproduce parts of its code and prompts. They are included with the
  permission of its owner, who is also the author of this kit.

To regenerate the sweep summary from a clean clone (no `runs/` directory, no keys, no network):

    uv run python scripts/sweep_report.py ibn-sweep-20261223

This reads `results/ibn-llm/raw/ibn-sweep-20261223-<arm>.jsonl` and rewrites
`results/ibn-llm/sweep.md`, `results/ibn-llm/2026-12-23-sweep.json` and `review/review-sheet.md`.
The only expected difference is the kit commit recorded in them. RESULTS.md is rebuilt from the
same records with:

    uv run o2c results results/ibn-llm/raw --strip-prefix ibn-sweep-20261223- --subject ibn-llm \
        --pair N1_old_route_haiku45:N2_new_code_haiku45 --pair N2_new_code_haiku45:N3_new_code_haiku55 \
        --pair V1_openai_source:N3_new_code_haiku55 --pair V1_openai_source:V3_sonnet55_native \
        --title "ibn-llm results: parity sweep" \
        --intro-file case-studies/ibn-llm/notes/results-intro.md --out case-studies/ibn-llm/RESULTS.md

