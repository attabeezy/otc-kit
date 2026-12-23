"""Scanner fixture (negative): look-alike names that are not OpenAI or LiteLLM."""

from myapp.search import completion


class Chat:
    class completions:  # noqa: N801
        @staticmethod
        def create(**kwargs):
            return kwargs


def suggest(prefix: str) -> list[str]:
    return completion(prefix, limit=5)


def local_chat() -> dict:
    chat = Chat()
    return chat.completions.create(model="local")
