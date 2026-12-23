"""Offline cost estimate per arm from character counts.

This is an estimate, not a measurement. Token counts are approximated as characters / 4 (a common
rule of thumb for English and JSON on BPE tokenizers). Claude Haiku 5.5 and Claude Sonnet 5.5 use a
newer tokenizer that produces about 30% more tokens than Haiku 4.5 for the same text
(claude-api skill, model-migration.md), so their counts are multiplied by 1.3. Thinking tokens
cannot be known offline; three scenarios bound them:

- low: no thinking, the output is the gold answer's length;
- mid: the answer plus 300 thinking tokens per call on models that think by default;
- high: every call uses its full max_tokens (an upper bound, used for cap checks before a pilot).

The real numbers come from a 5-item pilot per arm, read from response usage.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from o2c.pricing import cost_usd

CHARS_PER_TOKEN = 4.0
NEW_TOKENIZER_FACTOR = {"claude-haiku-5-5": 1.3, "claude-sonnet-5-5": 1.3}
THINKS_BY_DEFAULT = {"claude-haiku-5-5", "claude-sonnet-5-5"}
MID_THINKING_TOKENS = 300
MESSAGE_OVERHEAD_TOKENS = 8


def tokens_from_chars(chars: int, model: str) -> int:
    return math.ceil(chars / CHARS_PER_TOKEN * NEW_TOKENIZER_FACTOR.get(model, 1.0))


def max_tokens_for(arm: Any, module: Any) -> int:
    if arm.code == "old":
        return 512
    settings = getattr(module, "MODEL_SETTINGS", {}).get(arm.model)
    if settings is None:
        settings = getattr(module, "DEFAULT_SETTINGS", {"max_tokens": 4096})
    return int(settings["max_tokens"])


def prompt_chars(module: Any, intent: str, controller: str) -> int:
    few_shot = module._build_few_shot_text(controller)
    user = f"{few_shot}Intent: {intent}\nController: {controller}\nFlow rule:"
    return len(module.SYSTEM_PROMPT) + len(user)


def estimate_arm(
    arm: Any, items: list[dict], reps: int, clone: Path | None = None, module: Any = None
) -> dict:
    if module is None:
        from o2c.subjects.ibn_llm import load_subject_module

        module = load_subject_module(Path(clone), arm.ref)
    cap = max_tokens_for(arm, module)
    tin = tout_low = 0
    for it in items:
        tin += tokens_from_chars(prompt_chars(module, it["intent"], it["controller"]), arm.model)
        tin += MESSAGE_OVERHEAD_TOKENS
        answer = json.dumps(it["expected"], separators=(",", ":"))
        tout_low += tokens_from_chars(len(answer), arm.model)
    calls = len(items) * reps
    tin *= reps
    tout_low *= reps
    thinking = MID_THINKING_TOKENS if arm.model in THINKS_BY_DEFAULT else 0
    tout = {"low": tout_low, "mid": tout_low + thinking * calls, "high": cap * calls}
    return {
        "arm": arm.arm_id,
        "model": arm.model,
        "provider": arm.provider,
        "items": len(items),
        "reps": reps,
        "calls": calls,
        "max_tokens": cap,
        "input_tokens": tin,
        "output_tokens": tout,
        "cost_usd": {k: cost_usd(arm.model, tin, v) for k, v in tout.items()},
    }
