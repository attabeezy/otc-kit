# Scanner accuracy on hand-written fixtures

Date 2026-12-23, commit 99726a2, 30 fixture files (tests/fixtures/scanner/, hand-written and labelled before the scanner existed). Source: `results/scanner/2026-12-23-fixture-accuracy.json`, produced by `scripts/scanner_accuracy.py`.

| Measure | Result |
| --- | --- |
| Call sites found (recall) | 28 of 28 (100%) |
| Call sites missed | 0 |
| False positives | 0 |
| Model value correct, on found sites | 28 of 28 (100%) |
| Stream flag correct, on found sites | 28 of 28 (100%) |
| Async flag correct, on found sites | 28 of 28 (100%) |
| Response fields recall, on found sites | 35 of 35 (100%) |
| Response fields precision, on found sites | 35 of 35 (100%) |
| Client constructions found | 24 of 24 (100%) |
| Client false positives | 0 |
| Wrapper functions found | 4 of 4 (100%) |
| Wrapper false positives | 0 |

Per fixture misses and false positives:

- none
