"""Scanner fixture (reviewer probe): raw response wrapper after completions."""

from openai import OpenAI

client = OpenAI()


def raw(prompt: str):
    resp = client.chat.completions.with_raw_response.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.headers
