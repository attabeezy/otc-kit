from pkg.llm import client


def a(q):
    r = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5", messages=[{"role": "user", "content": q}]
    )
    return r.choices[0].message.content
