"""Price table (USD per million tokens) and cost from usage.

Sources: the claude-api skill's model table (cached 2026-11-03) for Claude models, and the
OpenRouter models API (checked 2026-12-23) for OpenRouter models, including openai/gpt-4.1-nano.
Claude cache reads are billed at 0.1x input unless the model has its own cache-read price, and
5-minute cache writes at 1.25x input. Claude Sonnet 5.5 has its own: cache reads at $0.10, not
$0.20 (claude-api skill, Sonnet 5.5 section: "same prices ($2 / $10 per MTok), except cache reads
at $0.10"). An earlier version used 0.1x for every model and over-priced Sonnet 5.5 sessions by
about 25%.
Claude Haiku 5.5 has a second rate card ($0.50 / $2.50) for prompts over 100K tokens.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Price:
    input: float
    output: float
    provider: str
    long_prompt: tuple[int, float, float] | None = None  # (threshold tokens, input, output)
    cache_read: float | None = None  # USD per MTok; None means 0.1x input


PRICES: dict[str, Price] = {
    "claude-haiku-5-5": Price(0.10, 0.50, "anthropic", (100_000, 0.50, 2.50)),
    "claude-sonnet-5-5": Price(2.00, 10.00, "anthropic", cache_read=0.10),
    "claude-haiku-4-5": Price(1.00, 5.00, "anthropic"),
    "anthropic/claude-haiku-4.5": Price(1.00, 5.00, "openrouter"),
    "openai/gpt-4.1-nano": Price(0.10, 0.40, "openrouter"),
}


def cost_usd(
    model: str,
    input_tokens: int,
    output_tokens: int,
    cache_read_tokens: int = 0,
    cache_write_tokens: int = 0,
) -> float:
    if model not in PRICES:
        raise KeyError(f"no price for model {model!r}")
    p = PRICES[model]
    rate_in, rate_out = p.input, p.output
    prompt = input_tokens + cache_read_tokens + cache_write_tokens
    if p.long_prompt and prompt > p.long_prompt[0]:
        rate_in, rate_out = p.long_prompt[1], p.long_prompt[2]
    total = input_tokens * rate_in + output_tokens * rate_out
    if p.provider == "anthropic":
        read_rate = p.cache_read if p.cache_read is not None else rate_in * 0.1
        total += cache_read_tokens * read_rate + cache_write_tokens * rate_in * 1.25
    else:
        total += (cache_read_tokens + cache_write_tokens) * rate_in
    return total / 1_000_000
