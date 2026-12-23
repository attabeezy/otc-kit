# openai-to-claude-kit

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
| ibn-llm parity: old route vs native API vs new model (N1, N2, N3) | not run | |
| Vendor case: gpt-4.1-nano via OpenRouter vs Claude Haiku 5.5 and Sonnet 5.5 (V1, V2, V3) | not run | |

Scanner results come from `scripts/scanner_accuracy.py` and `scripts/scan_subject.py`, both offline.

## Quick start

    git clone <url> && cd openai-to-claude-kit
    uv sync
    uv run o2c demo            # offline, no API key: scan and score the fixtures
    uv run o2c scan path/to/repo
    uv run pytest -q           # 28 tests; 5 need the ibn-llm clone at ../_subjects/ibn-llm and skip without it

Live runs (cost money, not run yet): copy `.env.example` to `.env`, add keys, then
`uv run python scripts/run_ibn_arm.py --arm <arm> --clone <ibn-llm clone> --limit 5 --live`. The
script checks the ledger caps before the first call and writes a `ledger.csv` row afterwards.

## How it works

    scanner.py   ast scan: clients (OpenAI, AsyncOpenAI, Azure, LiteLLM Router; base_url -> provider),
                 calls (chat.completions.create/parse, litellm.completion/acompletion), params,
                 model (literal, constant or dynamic), stream, async, response fields read, wrappers
    mapping.md   request and response mapping, each row cited to the claude-api skill or DECISIONS.md
    capture.py   swaps the client class the code builds for a recording client; one JSONL record per
                 item (docs/RECORD_FORMAT.md); replay clients serve saved responses with no network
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
