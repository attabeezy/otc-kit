"""Scanner fixture (negative call sites): other OpenAI endpoints and text mentions.

The string client.chat.completions.create(...) in this docstring is not a call.
"""

from openai import OpenAI

client = OpenAI()


def embed(text: str) -> list[float]:
    # client.chat.completions.create(model="gpt-4o") is commented out
    return client.embeddings.create(model="text-embedding-3-small", input=text).data[0].embedding


def legacy(prompt: str) -> str:
    return client.completions.create(model="gpt-3.5-turbo-instruct", prompt=prompt).choices[0].text


HELP = "call client.chat.completions.create to chat"
