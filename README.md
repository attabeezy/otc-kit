# otc-kit

Switch providers with evidence, not hope: find OpenAI-style model calls in a Python codebase, move
them to the Claude Messages API one call site at a time, and measure whether behaviour held.

Status: under construction. The scanner, mapping reference, capture/replay, parity metrics, ledger
and the ibn-llm migration branch are built and tested offline. No live model runs yet.

## Results

| Study | Result | Source |
| --- | --- | --- |
| Scanner on 30 hand-written fixtures (same author as the scanner) | 28 of 28 call sites found, 0 false positives; 24 of 24 clients; 35 of 35 response fields; 4 of 4 wrappers | `results/scanner/fixture-accuracy.md` |
| Scanner on ibn-llm (`f425ea5`), checked against a text search | 3 of 3 call sites, 0 false positives (the spec names 2; the third is `src/verify_llm_access.py`) | `results/scanner/ibn-llm-scan.md` |
| Scanner on agentdataset (`639999e`), checked against a text search | 3 of 3 `litellm.completion` call sites, 0 false positives | `results/scanner/agentdataset-scan.md` |
| ibn-llm live pilot, all arms, 5 items x 1 run (cost and failure modes, not parity) | No truncation or refusals; native Haiku 4.5 fenced 5 of 5 JSON replies that came back bare through OpenRouter; spend $0.022 | `case-studies/ibn-llm/RESULTS.md` |
| Rules on ibn-llm (`f425ea5`) | 3 call sites: 1 needs judgement (`response_format`), 2 stop because no test covers them; mechanical edits match the hand migration | `case-studies/ibn-llm/MIGRATION.md` |
| ibn-llm parity, 178 headline items x 3 reps: old route (N1) vs native API, same model (N2) vs Haiku 5.5 (N3) | Correct vs labels, mean: N1 62.4%, N2 62.7%, N3 72.5%. The code change did not move correctness, but the route did change output shape: native Haiku 4.5 fenced 549 of 606 JSON replies, OpenRouter 0. No truncation or refusals | `case-studies/ibn-llm/RESULTS.md` |
| Vendor case, 178 headline items x 3 reps: gpt-4.1-nano via OpenRouter (V1) vs Haiku 5.5 (V2 = N3) and Sonnet 5.5 (V3) | V1 49.1%, V2 72.5%, V3 78.5%. The evaluator misses Floodlight `enqueue` (15 Haiku 5.5 outputs in rep 0), so V2 is a lower bound | `case-studies/ibn-llm/RESULTS.md` |

Scanner results come from `scripts/scanner_accuracy.py` and `scripts/scan_subject.py`, both offline.

## Quick start

    git clone <url> && cd otc-kit
    uv sync
    uv run o2c demo            # offline, no API key: scan and score the fixtures
    uv run o2c scan path/to/repo
    uv run o2c plan path/to/repo --out MIGRATION.md   # rules: auto / assist / stop per call site
    uv run o2c results runs/<sweep> --pair A:B --out RESULTS.md
    uv run pytest -q           # 71 tests; 4 need the ibn-llm clone at ../_subjects/ibn-llm and skip without it

Live runs (cost money; the pilot and the parity sweeps have run, $2.51 in total): copy `.env.example` to `.env`, add keys, then
`uv run python scripts/run_ibn_arm.py --arm <arm> --clone <ibn-llm clone> --limit 5 --live`. The
script checks the ledger caps before the first call and writes a `ledger.csv` row afterwards.

## How it works

    scanner.py   ast scan: clients (OpenAI, AsyncOpenAI, Azure, LiteLLM Router; base_url -> provider),
                 calls (chat.completions.create/parse, litellm.completion/acompletion), params,
                 model (literal, constant or dynamic), stream, async, response fields read, wrappers
    mapping.md   request and response mapping, each row cited to the claude-api skill or DECISIONS.md
    capture.py   swaps the client class the code builds for a recording client; one JSONL record per
                 item (docs/RECORD_FORMAT.md); replay clients serve saved responses with no network
    rules.py     mechanical edits (client, method, model ID, system message, dropped or renamed
                 parameters, text-block join, usage fields) on ast byte offsets; everything else
                 is marked assist or stop; `o2c plan --apply` refuses on main/master
    report.py    MIGRATION.md from the rules plan, RESULTS.md from run records
    parity.py    parse, schema, correctness vs labels, agreement, truncation, refusals, latency,
                 tokens, cost per arm; ledger.py enforces per-provider caps
    subjects/    ibn-llm arms: old code/old route, new code/same model, new code/new model, plus the
                 OpenAI-source vendor case

The arms separate the code change from the model change. Differences from existing material: the
claude-api skill's `migrate` moves code between Claude models and stops on files that import other
providers' SDKs; the cookbook notebook on the OpenAI Agents SDK ports an agent framework to the Claude
Agent SDK. This kit handles direct chat-completions calls and measures the result
(`docs/PRIOR_ART.md`).

Case study: `case-studies/ibn-llm/README.md`.

## Limitations

- Scanner fixtures and scanner were written by the same person, so the fixture score is an upper
  bound. The two real repositories are small (3 call sites each).
- The scanner does not follow a response into another function (it flags `response_escapes`),
  resolve clients returned by factory functions (reported with low confidence), scan notebooks, or
  find environment-variable checks for the old provider key (ibn-llm had one in a script).
- `response_format={"type": "json_object"}` has no direct Claude equivalent; see the mapping
  reference, row 11.
- Cost figures in the case study are character-based estimates, not measurements.
- Python only; chat completions only (no embeddings, images, audio, assistants).

## More

- `skills/openai-to-claude/references/mapping.md`: the mapping reference.
- `docs/PRIOR_ART.md`, `docs/RECORD_FORMAT.md`.
- `ledger.csv`: every dollar spent (none so far).
