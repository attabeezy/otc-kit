"""Scanner fixture: per-request options with with_options()."""

from openai import OpenAI

client = OpenAI()


def quick(prompt: str) -> str:
    resp = client.with_options(timeout=5, max_retries=1).chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.choices[0].message.content
