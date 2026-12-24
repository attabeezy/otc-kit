from openai import OpenAI

client = OpenAI()


def run(q):
    r = client.chat.completions.create(model="gpt-4o", max_tokens=50, messages=[{"role": "user", "content": q}])
    if r.choices[0].finish_reason == "length":
        raise ValueError("cut")
    return r.choices[0].message.content, r.usage.total_tokens
