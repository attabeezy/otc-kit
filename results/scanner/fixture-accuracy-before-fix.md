# Scanner accuracy on hand-written fixtures, before the fix for f31-f34

This is the run committed in df5f237, restored unchanged apart from this note and the source file name. It was made after the reviewer's 4 fixtures were added and before the scanner was changed for them (commit 132eda6). The current result is in `fixture-accuracy.md`.

Date 2026-12-24, commit 0ce3722-dirty, 34 fixture files (tests/fixtures/scanner/, hand-written; f01-f30 labelled before the scanner existed, f31-f34 from reviewer probes, labelled before the scanner was changed for them). Source: `results/scanner/2026-12-24-fixture-accuracy-before-fix.json` (committed in df5f237 as `2026-12-24-fixture-accuracy.json`), produced by `scripts/scanner_accuracy.py`.

| Measure | Result |
| --- | --- |
| Call sites found (recall) | 28 of 32 (88%) |
| Call sites missed | 4 |
| False positives | 0 |
| Model value correct, on found sites | 28 of 28 (100%) |
| Stream flag correct, on found sites | 28 of 28 (100%) |
| Async flag correct, on found sites | 28 of 28 (100%) |
| Response fields recall, on found sites | 35 of 35 (100%) |
| Response fields precision, on found sites | 35 of 35 (100%) |
| Client constructions found | 28 of 28 (100%) |
| Client false positives | 0 |
| Wrapper functions found | 4 of 4 (100%) |
| Wrapper false positives | 0 |

Per fixture misses and false positives:

- f31_with_raw_response.py: missed [[9, 'openai.chat.completions.create']], false positives []
- f32_chat_alias.py: missed [[9, 'openai.chat.completions.create']], false positives []
- f33_completions_alias.py: missed [[10, 'openai.chat.completions.create']], false positives []
- f34_responses_api.py: missed [[9, 'openai.responses.create']], false positives []
