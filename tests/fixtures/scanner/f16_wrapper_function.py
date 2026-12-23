"""Scanner fixture: a wrapper function used by several callers."""

from openai import OpenAI

client = OpenAI()


def ask_llm(prompt: str, model: str = "gpt-4o-mini", max_tokens: int = 256) -> str:
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
    )
    return resp.choices[0].message.content


def title(text: str) -> str:
    return ask_llm(f"Title for: {text}")


def summary(text: str) -> str:
    return ask_llm(f"Summarize: {text}", model="gpt-4o", max_tokens=512)
