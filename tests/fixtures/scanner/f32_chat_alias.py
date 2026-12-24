"""Scanner fixture (reviewer probe): the chat namespace bound to a name."""

from openai import OpenAI

chat = OpenAI().chat


def ask(prompt: str) -> str:
    r = chat.completions.create(model="gpt-4o-mini", messages=[{"role": "user", "content": prompt}])
    return r.choices[0].message.content
