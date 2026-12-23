"""Scanner fixture: model name from the environment."""

import os

from openai import OpenAI

client = OpenAI()


def run(prompt: str) -> str:
    resp = client.chat.completions.create(
        model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.choices[0].message.content
