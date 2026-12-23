Status of the stops, compared with the hand migration on branch `o2c/native-anthropic`
(`case-studies/ibn-llm/patches/native-anthropic/`):

- `src/conflict/legacy/parse_rule.py:284` (`_parse_via_llm`). The stop fired because no test
  mentions the function. The branch adds `tests/test_legacy_llm_fallback.py` (4 tests, mocked
  client) in the same commit that changes the call. With that test in place, the stop condition
  no longer holds.
- `src/verify_llm_access.py:12` (module-level probe script). The stop fired: no test covers it.
  The branch changes it anyway (commit 3 of 3) without adding a test. The stop rule stays as
  written, with no exemption for probe scripts. This change is awaiting the repository owner's review, and is
  not approved.
- `src/parser/intent_parser.py:336` (`translate_intent`). The one assist item, `response_format`,
  was resolved on the branch as prompt plus ibn-llm's own `_validate_schema` (mapping row 11,
  option a). A closed schema for `output_config.format` cannot express the open `match` objects.
