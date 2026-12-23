"""Scanner fixture: direct synchronous client."""

from openai import OpenAI

client = OpenAI()


def summarize(text: str) -> str:
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": text}],
        max_tokens=200,
    )
    return resp.choices[0].message.content
