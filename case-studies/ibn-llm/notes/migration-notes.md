Status of the stops, compared with the hand migration on branch `o2c/native-anthropic`
(`case-studies/ibn-llm/patches/native-anthropic/`):

- `src/conflict/legacy/parse_rule.py:284` (`_parse_via_llm`). The stop fired because no test
  mentions the function. The branch adds `tests/test_legacy_llm_fallback.py` (4 tests, mocked
  client) in the same commit that changes the call. With that test in place, the stop condition
  no longer holds.
- `src/verify_llm_access.py:12` (module-level probe script). The stop fired on
  src/verify_llm_access.py (no test covers it). The branch changes it (commit 3 of 3) without
  adding a test. The repository owner reviewed and approved the change on 2026-12-24. The stop
  rule is unchanged, with no exemption for probe scripts; this is the stop-and-ask path working
  as designed.
- `src/parser/intent_parser.py:336` (`translate_intent`). The one assist item, `response_format`,
  was resolved on the branch as prompt plus ibn-llm's own `_validate_schema` (mapping row 11,
  option a). A closed schema for `output_config.format` cannot express the open `match` objects.

Settings and loose ends not covered by the plan:

- `_parse_via_llm` on the branch calls `claude-haiku-4-5` with `max_tokens=512` directly. It does
  not use `intent_parser.MODEL_SETTINGS`, so a later model change has to update two places.
- ibn-llm's prose docs still describe the OpenRouter route and were not updated by the migration:
  `docs/archive/translation_methodology.md` (line 25) and `docs/RESEARCH.md` (line 112).
- The branch's `uv.lock` diff includes churn from a newer `uv` (lock format and metadata), not
  only the added `anthropic` dependency.
- Only `translate_intent` was exercised live (the parity sweep). `_parse_via_llm` has mocked
  tests (`tests/test_legacy_llm_fallback.py`); `verify_llm_access.py` has none.
- The test gate in this plan now requires a test that imports the module and uses the function
  (resolved with ast). An earlier version matched the function name as a word in any test file
  and listed three test files for `translate_intent`; only `tests/test_parser.py` imports it.
