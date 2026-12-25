# Original project spec

This is the plan the project was built from, kept as written (2026-12-25). Where the build departed from it, or a fact in it proved wrong when checked against current documentation, the README, docs/WALKTHROUGH.md and the results say so.

# openai-to-claude-kit

A Skill and command line tool that moves a Python codebase from OpenAI-compatible calls (OpenAI SDK, OpenRouter, LiteLLM) to Anthropic's Claude API, then measures whether behaviour held.

## 1. Why this project

| Duty in the posting | What this project shows |
| --- | --- |
| Integration patterns and code examples | Side-by-side mappings that run |
| Implementation support during evaluations | Moving an existing codebase safely |
| Evaluation frameworks | Parity tests before and after |
| Skills with the SDK and API | A packaged migration Skill |

One-line pitch: "Switch providers with evidence, not hope."

## 2. What already exists, and the gap

Anthropic's claude-api skill migrates code between Claude models (/claude-api migrate). Its documentation says it does not activate for code that imports other AI SDKs such as OpenAI. Community skills list API mappings. This project's difference is provider migration with automated parity evidence. Do not rebuild Claude-to-Claude migration; hand that step to the official skill.

## 3. Scope

In scope: Python; chat completions; system messages; JSON output; tool calling; streaming; retries; token and cost accounting.

Out of scope: embeddings, images, audio, assistants or threads APIs, TypeScript, automatic commits.

## 4. Workflow

1. Scan: find every model call with Python's ast module. Record file, line, parameters and response fields read.
2. Capture: run the existing code on a fixed input set and save requests and outputs (the baseline).
3. Plan: write MIGRATION.md listing each call site, the proposed change and its risk.
4. Apply: edit on a branch, one call site at a time, after approval.
5. Verify: run the same inputs against the new code.
6. Report: parity, differences, cost and latency.

## 5. Mapping and hazards

Verify every row against current documentation before coding it.

| OpenAI-style | Claude Messages API | Hazard |
| --- | --- | --- |
| system role inside messages | top-level system parameter | Multiple system messages need merging |
| max_tokens optional | max_tokens required | Low limits truncate, especially with thinking |
| choices[0].message.content | list of content blocks | Code assuming the first block is text breaks |
| response_format | structured outputs | Schema features differ |
| tools with function wrapper | tools with input_schema | Result messages have a different shape |
| tool_choice forced | restricted on some current models | Can return a 400 error |
| temperature, top_p | restricted on some current models | Can return a 400 error |
| assistant prefill | restricted on some current models | Use structured outputs |
| finish_reason | stop_reason | Handle max_tokens, tool_use and refusal |
| usage field names | input_tokens, output_tokens, cache fields | Cost code breaks silently |

The Sonnet 5.6 documentation says thinking is adaptive and always on, with depth set by effort. Recheck token limits and response parsing with that in mind.

## 6. Real test subjects

Work on branches or forks so published results stay reproducible.

1. ibn-llm: src/parser/intent_parser.py and src/conflict/legacy/parse_rule.py call Claude Haiku 4.5 through OpenRouter using the OpenAI SDK. They use a system role message, max_tokens 512, JSON mode and manual code fence stripping.
2. agentdataset: model access goes through LiteLLM. This tests a wrapper layer rather than a direct SDK.
3. One public third-party project with a permissive licence and tests, so the tool is not only proven on your own style. Credit it and keep the change in a fork.

The ibn-llm and agentdataset work is a move to the native API, not a change of vendor, since they already call Claude. State that plainly.

The vendor change is tested with OpenAI models through OpenRouter: on a branch, point the ibn-llm intent parser at an inexpensive OpenAI model, record a baseline, then migrate to Claude. This gives a real OpenAI-to-Claude case on real code. Label it as a branch configured for the test, not as how ibn-llm was built. A third-party project is optional.

## 7. Components

- scanner.py: ast detection of client construction, create calls and response access.
- capture.py: records baseline requests and responses.
- rules.py: deterministic transforms for simple cases.
- assist: Claude, guided by the Skill, handles cases the rules cannot.
- parity.py: compares outputs.
- report.py: writes MIGRATION.md and RESULTS.md.
- skills/openai-to-claude/SKILL.md: workflow, mapping reference, stop-and-ask conditions.

Stop and ask when: a parameter has no equivalent, behaviour depends on logprobs or multiple choices, or tests do not exist for a changed path.

## 8. Parity evaluation

Three arms where useful:
- Old code, old route.
- New code, same Claude model, native API. This isolates the code change.
- New code, current Claude model. This isolates the model change.

For the vendor case the arms are: OpenAI model through OpenRouter, then Claude Haiku and Claude Sonnet on the native API with the migrated code. Task correctness against labels is the headline metric there.

Separating code changes from model changes is the strongest idea in the project.

Metrics:
- Parse success rate.
- Schema validity.
- Task correctness against labels.
- Exact agreement with baseline (report it, but do not treat disagreement as failure without checking).
- Truncation and refusal counts.
- Latency, tokens and cost per item.

Use at least 100 inputs for ibn-llm intents. Hand-review every disagreement in a 30-item sample. Run each arm 3 times to see natural variation.

## 9. Scanner tests

Write 25 to 30 small fixture files: direct client, async client, streaming, tools, LiteLLM, aliased imports, wrapper functions, dynamic model names. Measure call sites found, missed and falsely reported.

## 10. Repository layout

    openai-to-claude-kit/
      README.md
      pyproject.toml
      src/o2c/{scanner,capture,rules,parity,report,cli}.py
      skills/openai-to-claude/{SKILL.md,references/mapping.md}
      fixtures/
      case-studies/{ibn-llm,agentdataset,third-party}/
      tests/

Commands:

    o2c scan path/to/repo
    o2c capture --inputs inputs.jsonl
    o2c plan
    o2c verify --baseline runs/old --candidate runs/new

## 11. Plan (full version, 8 days)

| Date | Work |
| --- | --- |
| Dec 24 | Read official docs and claude-api skill; fixtures |
| Dec 25 | Scanner and tests |
| Dec 26 | Capture and ibn-llm baseline |
| Dec 27 | Migrate ibn-llm; rules |
| Dec 28 | Parity runs and report |
| Dec 29 | Skill |
| Dec 30 | agentdataset or third-party case |
| Dec 31 | README and clean install test |

Small version (2 days), if this is the second project: the Skill, the mapping reference and one ibn-llm case study with the OpenAI-to-Claude comparison. Skip the scanner.

## 12. Budget (estimate, of $20)

Short calls: 100 inputs x 3 arms x 3 repeats is 900 calls. At about 1.5k input and 500 output tokens, that is under $1 on Haiku 5.5 and about $7 on Sonnet at $2 and $10 per million tokens. OpenRouter credit is $5.85, separate from the Anthropic credit. Plan on $1.50 for the Claude old-route baseline and $3 for OpenAI source runs, and measure 5 calls before each sweep.

## 13. Risks

- Old model or route no longer available: record that and compare the two native arms.
- Claude Code solving the migration unaided: include that as a baseline and report what your Skill adds.
- Overclaiming: say which patterns are unsupported.

## 14. Definition of done

- A case study with a real diff and a results table.
- Scanner accuracy on fixtures (full version).
- At least one behaviour difference found, explained and fixed or documented.
- Clean clone runs the report from saved outputs without a key.
