"""Scanner fixture: the create method bound to a local name before the call (hard case)."""

from openai import OpenAI

client = OpenAI()
create = client.chat.completions.create


def run(prompt: str) -> str:
    resp = create(model="gpt-4o-mini", messages=[{"role": "user", "content": prompt}])
    return resp.choices[0].message.content
