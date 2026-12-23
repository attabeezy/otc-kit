"""Scanner fixture: litellm acompletion imported by name."""

from litellm import acompletion


async def generate(prompt: str) -> str:
    response = await acompletion(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
    )
    return response["choices"][0]["message"]["content"]
