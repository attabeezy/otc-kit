"""Scanner fixture: two call sites in one file, usage fields read."""

from openai import OpenAI

client = OpenAI()


def draft(topic: str) -> str:
    r = client.chat.completions.create(model="gpt-4o-mini", messages=[{"role": "user", "content": topic}])
    return r.choices[0].message.content


def critique(text: str) -> tuple[str, int]:
    r2 = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": f"Critique: {text}"}],
    )
    tokens = r2.usage.total_tokens
    return r2.choices[0].message.content, tokens
