"""Scanner fixture: async streaming."""

from openai import AsyncOpenAI


async def stream_reply(prompt: str) -> list[str]:
    client = AsyncOpenAI()
    out = []
    stream = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        stream=True,
        temperature=0.2,
    )
    async for event in stream:
        out.append(event.choices[0].delta.content or "")
        if event.choices[0].finish_reason == "length":
            break
    return out
