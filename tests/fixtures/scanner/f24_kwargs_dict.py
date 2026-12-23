"""Scanner fixture: request parameters passed as **kwargs."""

from openai import OpenAI

client = OpenAI()


def run(prompt: str, **overrides) -> str:
    params = {"model": "gpt-4o-mini", "messages": [{"role": "user", "content": prompt}]}
    params.update(overrides)
    resp = client.chat.completions.create(**params)
    return resp.choices[0].message.content
