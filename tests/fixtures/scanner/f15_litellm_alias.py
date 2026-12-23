"""Scanner fixture: litellm completion under an alias, streaming."""

from litellm import completion as llm_call


def stream(prompt: str):
    for part in llm_call(model="gpt-4o", messages=[{"role": "user", "content": prompt}], stream=True):
        yield part.choices[0].delta.content or ""
