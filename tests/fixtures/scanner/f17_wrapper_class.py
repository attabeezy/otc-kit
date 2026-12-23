"""Scanner fixture: client stored on self inside a wrapper class."""

from openai import OpenAI


class LLM:
    def __init__(self, model: str):
        self.client = OpenAI()
        self.model = model

    def complete(self, prompt: str) -> str:
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content


def main():
    bot = LLM("gpt-4o-mini")
    print(bot.complete("hello"))
