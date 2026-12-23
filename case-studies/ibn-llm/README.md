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
