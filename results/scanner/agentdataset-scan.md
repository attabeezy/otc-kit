# Scan of agentdataset at 639999e

Date 2026-12-23, kit commit 4689397-dirty. Source: `results/scanner/2026-12-23-agentdataset-scan.json`, produced by `scripts/scan_subject.py`.

```
Scanned 61 files under <agentdataset clone>
Clients: 0
Call sites: 3
  agentdataset/core/extractor.py:441  litellm.completion  model=<dynamic: m>  stream=False  async=False  confidence=high
      params: model, messages, response_format, api_key, temperature, num_retries
      fields read: choices, choices[0].message.content
  agentdataset/core/extractor.py:554  litellm.completion  model=<dynamic: m>  stream=False  async=False  confidence=high
      params: model, messages, api_key, temperature, num_retries
      fields read: choices, choices[0].message.content
  benchmark.py:1299  litellm.completion  model=<dynamic: p['model']>  stream=False  async=False  confidence=high
      params: model, messages, response_format, num_retries
      fields read: usage.prompt_tokens, usage.completion_tokens
Wrappers: 0
```
