from openai import OpenAI as C


def b(q):
    cl = C(base_url="https://openrouter.ai/api/v1")
    r = cl.with_options(timeout=5).chat.completions.create(
        model="anthropic/claude-haiku-4.5", max_tokens=100, messages=[{"role": "user", "content": q}]
    )
    return r.choices[0].message.content
