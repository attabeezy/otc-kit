from openai import OpenAI

client = OpenAI()
SYS = "x"


def f(q):
    r = client.chat.completions.create(model="claude-haiku-4-5", max_tokens=50, metadata={"job": "x"},
        messages=[{"role": "developer", "content": "be brief"}, {"role": "user", "content": q}])
    return r.choices[0].message.content


def g(q):
    r = client.chat.completions.create(model="claude-haiku-4-5", max_tokens=50, user="u1",
        messages=[{"role": "user", "content": q}, {"role": "system", "content": "late"}])
    return r.choices[0].message.content


def h(q):
    r = client.chat.completions.create(model="claude-haiku-4-5", max_tokens=50,
        messages=[{"role": "system", "content": "a"}, {"role": "system", "content": "b"},
                  {"role": "user", "content": q}])
    return r.choices[0].message.content


def k(q):
    r = client.chat.completions.create(model="claude-haiku-4-5", max_tokens=50,
        metadata={"user_id": "u"},
        messages=[{"role": "system", "content": SYS}, {"role": "developer", "content": "b"},
                  {"role": "user", "content": q}])
    return r.choices[0].message.content
