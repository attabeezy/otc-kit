"""Scanner fixture: litellm.completion."""

import litellm


def generate(prompt: str) -> str:
    response = litellm.completion(
        model="anthropic/claude-haiku-4-5",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=300,
    )
    return response.choices[0].message.content
