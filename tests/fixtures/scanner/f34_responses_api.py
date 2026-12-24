"""Scanner fixture (reviewer probe): the Responses API, detected but not supported."""

from openai import OpenAI

client = OpenAI()


def ask(prompt: str) -> str:
    r = client.responses.create(model="gpt-4o-mini", input=prompt)
    return r.output_text
