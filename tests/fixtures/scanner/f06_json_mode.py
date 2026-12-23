"""Scanner fixture: JSON mode with response_format."""

import json

from openai import OpenAI

client = OpenAI()


def extract(text: str) -> dict:
    r = client.chat.completions.create(
        model="gpt-4o-mini",
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": "Return JSON with keys name and age."},
            {"role": "user", "content": text},
        ],
        seed=7,
    )
    return json.loads(r.choices[0].message.content)
