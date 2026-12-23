"""Scanner fixture: client constructed inline and response read in the same expression."""

from openai import OpenAI


def one_shot(prompt: str) -> str:
    return (
        OpenAI()
        .chat.completions.create(model="gpt-4o-mini", messages=[{"role": "user", "content": prompt}])
        .choices[0]
        .message.content
    )
