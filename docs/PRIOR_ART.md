# Prior art and how this kit differs

Checked 2026-12-23.

## Anthropic cookbook: migrating from the OpenAI Agents SDK

Source: `claude_agent_sdk/04_migrating_from_openai_agents_sdk.ipynb` in anthropics/claude-cookbooks
(MIT), read at commit `6456e20168a6041444f863c702f8b742497b27a1` via `gh api`.

What it does: ports one small agent (an expense approval agent with one tool and one input guardrail)
from the OpenAI Agents SDK (`openai-agents` 0.9.3) to the Claude Agent SDK. It maps
`@function_tool` to `@tool` + `create_sdk_mcp_server`, `Agent(...)` to `ClaudeAgentOptions`,
guardrails to plain pre/post checks or a `UserPromptSubmit` hook, `Runner.run` to `ClaudeSDKClient`,
sessions to `resume=`, and shows tracing and automatic prompt caching. Its comparison is three
hand-picked inputs run through both SDKs, live.

How this kit differs:

| | Cookbook notebook | This kit |
| --- | --- | --- |
| Source API | OpenAI Agents SDK (agent framework) | `chat.completions.create` via the OpenAI SDK, OpenRouter or LiteLLM (single calls) |
| Target | Claude Agent SDK (Claude Code runtime, built-in tools) | Claude Messages API via the `anthropic` SDK |
| Code under change | Example written for the notebook | Existing repositories (ibn-llm, agentdataset), on branches |
| Finding call sites | By hand | `ast` scanner with measured recall and precision on labelled fixtures |
| Evidence | Three inputs, eyeballed | Labelled input set (>= 100 items), parse/schema/correctness/agreement/truncation/refusal/latency/token/cost metrics, three arms that separate the code change from the model change |
| Request-level hazards | Not covered (the Agent SDK hides the request) | Covered row by row: `max_tokens` with default thinking, sampling parameters, `response_format`, forced `tool_choice`, `finish_reason`, usage fields (see `skills/openai-to-claude/references/mapping.md`) |

The two are complementary: an agent built on the OpenAI Agents SDK should start from the cookbook;
code that makes direct chat-completions calls is what this kit is for.

## claude-api skill

The claude-api skill's `migrate` subcommand moves code between Claude models. Its "Before You Start"
section tells it to stop when a file imports another provider's SDK (`import openai`, `OpenAI(`), so it
does not do the OpenAI-to-Claude step. This kit does that step, then hands any Claude-to-Claude model
change (for example Haiku 4.5 to Haiku 5.5) to the official skill's guidance rather than rebuilding it.
