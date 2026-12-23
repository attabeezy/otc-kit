"""Scanner fixture: base_url from the environment, so the provider is unknown statically."""

import os

from openai import OpenAI

client = OpenAI(base_url=os.environ.get("LLM_BASE_URL"), api_key=os.environ["LLM_KEY"])


def ask(prompt: str) -> str:
    resp = client.chat.completions.create(
        model="gpt-4o-mini", messages=[{"role": "user", "content": prompt}]
    )
    return resp.choices[0].message.content
