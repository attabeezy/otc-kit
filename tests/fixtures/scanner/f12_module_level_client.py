"""Scanner fixture: module-level default client (openai.chat.completions.create)."""

import openai


def ping() -> str:
    resp = openai.chat.completions.create(
        model="gpt-4o-mini", messages=[{"role": "user", "content": "ping"}]
    )
    return resp.choices[0].message.content
