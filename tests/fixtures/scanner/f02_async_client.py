"""Scanner fixture: async client with await."""

import asyncio

from openai import AsyncOpenAI

aclient = AsyncOpenAI()


async def answer(question: str) -> str:
    response = await aclient.chat.completions.create(
        model="gpt-4.1-nano",
        messages=[
            {"role": "system", "content": "Be brief."},
            {"role": "user", "content": question},
        ],
    )
    return response.choices[0].message.content


if __name__ == "__main__":
    print(asyncio.run(answer("hi")))
