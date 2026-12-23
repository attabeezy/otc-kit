"""Scanner fixture: tool calling."""

import json

from openai import OpenAI

client = OpenAI()

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Weather for a city",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string"}},
                "required": ["city"],
            },
        },
    }
]


def run(question: str):
    completion = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": question}],
        tools=TOOLS,
        tool_choice="required",
    )
    choice = completion.choices[0]
    if choice.finish_reason == "tool_calls":
        call = choice.message.tool_calls[0]
        return call.function.name, json.loads(call.function.arguments)
    return None, choice.message.content
