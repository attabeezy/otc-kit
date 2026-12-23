# Scanner fixtures (hand-written)

These 30 Python files are hand-written test fixtures, not code from real projects. Each
`fNN_name.py` has a label file `fNN_name.expected.json`, written by hand before the scanner existed
(see git history: the fixtures and labels were committed before `src/o2c/scanner.py`).

Label fields:

- `call_sites`: every model call the scanner should report.
  - `line`: the line on which the called name (`create`, `parse`, `completion`, ...) appears.
  - `api`: `openai.chat.completions.create`, `openai.chat.completions.parse`, `litellm.completion`,
    `litellm.acompletion` or `litellm.Router.completion`.
  - `model`: the model string if it is known statically (a literal or a module-level constant),
    otherwise `null`.
  - `stream`: `true`, `false`, or `null` when it cannot be known statically.
  - `async`: whether the call is awaited (or is `acompletion`).
  - `fields`: response fields the code reads, normalised to `choices[0].message.content` form.
- `clients`: client constructions (`OpenAI`, `AsyncOpenAI`, `AzureOpenAI`, LiteLLM `Router`), with
  `provider` one of `openai`, `openrouter`, `azure`, `litellm`, `dynamic`.
- `wrappers`: functions whose model or client is chosen by the caller (a parameter or an attribute
  of `self`).

Out of scope by label: `embeddings.create` and legacy `completions.create` (spec sec. 3), and text
that only mentions an API in a comment, docstring or string.
