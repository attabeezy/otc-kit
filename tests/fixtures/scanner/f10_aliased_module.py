"""Scanner fixture: aliased module import."""

import openai as oai

llm = oai.OpenAI()


def chat(msg: str) -> str:
    result = llm.chat.completions.create(model="gpt-4o", messages=[{"role": "user", "content": msg}])
    return result.choices[0].message.content
