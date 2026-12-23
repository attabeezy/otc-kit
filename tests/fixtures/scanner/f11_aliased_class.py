"""Scanner fixture: aliased class import."""

from openai import OpenAI as LLMClient

backend = LLMClient(timeout=30)


def reply(msg: str) -> str:
    r = backend.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": msg}],
        stop=["\n\n"],
    )
    return r.choices[0].message.content
