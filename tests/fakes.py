"""Fake SDK clients for tests. They return hand-written responses; nothing here calls a network."""

from __future__ import annotations

from types import SimpleNamespace


def openai_response(text, finish="stop", prompt=100, completion=20, cached=0, cost=None):
    return SimpleNamespace(
        model="fake-openai",
        choices=[SimpleNamespace(message=SimpleNamespace(content=text), finish_reason=finish)],
        usage=SimpleNamespace(
            prompt_tokens=prompt,
            completion_tokens=completion,
            prompt_tokens_details=SimpleNamespace(cached_tokens=cached),
            cost=cost,
        ),
    )


def anthropic_response(blocks, stop="end_turn", inp=100, out=20, details=None):
    content = []
    for kind, value in blocks:
        if kind == "text":
            content.append(SimpleNamespace(type="text", text=value))
        else:
            content.append(SimpleNamespace(type="thinking", thinking="", signature="sig"))
    return SimpleNamespace(
        model="fake-claude",
        content=content,
        stop_reason=stop,
        stop_details=details,
        usage=SimpleNamespace(
            input_tokens=inp,
            output_tokens=out,
            cache_read_input_tokens=0,
            cache_creation_input_tokens=0,
        ),
    )


class FakeOpenAI:
    """Stands in for openai.OpenAI; serves queued responses in order."""

    queue: list = []

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        outer = self

        class _C:
            def create(self, **kw):
                outer.last_request = kw
                item = FakeOpenAI.queue.pop(0)
                if isinstance(item, Exception):
                    raise item
                return item

        self.chat = SimpleNamespace(completions=_C())


class FakeAnthropic:
    """Stands in for anthropic.Anthropic; serves queued responses in order."""

    queue: list = []

    def __init__(self, **kwargs):
        outer = self

        class _M:
            def create(self, **kw):
                outer.last_request = kw
                item = FakeAnthropic.queue.pop(0)
                if isinstance(item, Exception):
                    raise item
                return item

        self.messages = _M()
