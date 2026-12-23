# Scan of ibn-llm at f425ea5

Date 2026-12-23, kit commit 4689397. Source: `results/scanner/2026-12-23-ibn-llm-scan.json`, produced by `scripts/scan_subject.py`.

```
Scanned 51 files under <ibn-llm clone>
Clients: 3
  src/conflict/legacy/parse_rule.py:274  OpenAI  provider=openrouter
  src/parser/intent_parser.py:322  OpenAI  provider=openrouter
  src/verify_llm_access.py:11  OpenAI  provider=openrouter
Call sites: 3
  src/conflict/legacy/parse_rule.py:284  openai.chat.completions.create  model=anthropic/claude-haiku-4.5  stream=False  async=False  confidence=high
      params: model, max_tokens, messages
      fields read: choices[0].message.content
  src/parser/intent_parser.py:336  openai.chat.completions.create  model=anthropic/claude-haiku-4.5  stream=False  async=False  confidence=high
      params: model, max_tokens, messages, response_format
      fields read: choices[0].message.content
  src/verify_llm_access.py:12  openai.chat.completions.create  model=anthropic/claude-haiku-4.5  stream=False  async=False  confidence=high
      params: model, max_tokens, messages
      fields read: choices[0].message.content
Wrappers: 0
```
