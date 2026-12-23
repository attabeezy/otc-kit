"""Scanner fixture: base_url and model held in module constants."""

from openai import OpenAI

OPENROUTER_URL = "https://openrouter.ai/api/v1"
MODEL = "openai/gpt-4.1-nano"

client = OpenAI(base_url=OPENROUTER_URL, api_key="placeholder")


def classify(text: str) -> str:
    out = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": text}])
    print(out.usage.prompt_tokens, out.usage.completion_tokens)
    return out.choices[0].message.content
