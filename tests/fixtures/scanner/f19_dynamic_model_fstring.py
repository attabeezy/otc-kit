"""Scanner fixture: model name built with an f-string."""

from openai import OpenAI

client = OpenAI(base_url="https://openrouter.ai/api/v1")


def run(vendor: str, name: str, prompt: str) -> str:
    resp = client.chat.completions.create(
        model=f"{vendor}/{name}",
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.choices[0].message.content
