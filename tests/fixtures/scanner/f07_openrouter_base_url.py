"""Scanner fixture: OpenAI SDK pointed at OpenRouter with a literal base_url."""

import os

import openai


def translate(text: str) -> str:
    client = openai.OpenAI(
        api_key=os.environ["OPENROUTER_API_KEY"],
        base_url="https://openrouter.ai/api/v1",
    )
    response = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        max_tokens=512,
        messages=[{"role": "user", "content": text}],
    )
    return response.choices[0].message.content.strip()
