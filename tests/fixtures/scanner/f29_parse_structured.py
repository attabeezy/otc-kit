"""Scanner fixture: structured outputs with chat.completions.parse."""

from openai import OpenAI
from pydantic import BaseModel


class Person(BaseModel):
    name: str
    age: int


client = OpenAI()


def extract(text: str) -> Person:
    completion = client.chat.completions.parse(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": text}],
        response_format=Person,
    )
    return completion.choices[0].message.parsed
