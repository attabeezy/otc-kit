"""Scanner fixture (reviewer probe): the completions namespace bound to a name."""

from openai import OpenAI

client = OpenAI()
comp = client.chat.completions


def ask(prompt: str) -> str:
    r = comp.create(model="gpt-4o-mini", messages=[{"role": "user", "content": prompt}])
    return r.choices[0].message.content
