"""Scanner fixture (negative): native Anthropic SDK; nothing to migrate."""

import anthropic

client = anthropic.Anthropic()


def run(prompt: str) -> str:
    msg = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(b.text for b in msg.content if b.type == "text")
