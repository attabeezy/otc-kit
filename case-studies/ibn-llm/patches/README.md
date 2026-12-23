# ibn-llm patches

`git format-patch` exports of the two branches in the local ibn-llm clone, against upstream commit
f425ea5. They let anyone reproduce the migrated code without the untracked clone.

- `native-anthropic/`: 3 commits. The three OpenRouter call sites move to `anthropic.Anthropic().messages.create`.
- `test-openai-source-model/`: 1 commit. Sets `OPENROUTER_MODEL = "openai/gpt-4.1-nano"`, test only.

To apply: clone ibn-llm, `git checkout -b o2c f425ea5`, then `git am <dir>/*.patch`. On 2026-12-23
both sets applied cleanly, and the resulting trees were identical to the clone's branches.

Edits after export: the author line was replaced with a neutral placeholder, and the source commit
hashes in the mbox `From` lines were zeroed. A search for keys, home paths and email addresses
found nothing else.
