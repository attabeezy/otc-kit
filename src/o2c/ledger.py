"""Spend ledger (format: _shared/LEDGER.md) with per-provider caps.

Caps for this project (SUPER_PROMPT budget table):
- anthropic: $4.00
- openrouter: $5.50 in total, of which $1.50 for the ibn-llm old-route baseline (Claude models via
  OpenRouter, model IDs starting "anthropic/") and $3.00 for OpenAI source-model runs (model IDs
  starting "openai/").

Live code paths call check_cap() with the estimated cost of the batch before making any call, and
append_row() after the batch, even when it failed part way. Offline and recorded runs write nothing.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from o2c.provenance import REPO_ROOT, utc_now

HEADER = [
    "timestamp",
    "project",
    "script",
    "provider",
    "model",
    "calls",
    "input_tokens",
    "output_tokens",
    "cache_read_tokens",
    "cache_write_tokens",
    "cost_usd",
    "cost_source",
    "note",
]
PROJECT = "openai-to-claude-kit"
DEFAULT_LEDGER = REPO_ROOT / "ledger.csv"
PROVIDERS = ("anthropic", "openrouter")
COST_SOURCES = ("result_message", "api_usage_x_price", "openrouter_usage")
CAPS = {"anthropic": 4.00, "openrouter": 5.50}
SUB_CAPS = {("openrouter", "anthropic/"): 1.50, ("openrouter", "openai/"): 3.00}


class CapExceeded(RuntimeError):
    pass


@dataclass
class Row:
    script: str
    provider: str
    model: str
    calls: int
    input_tokens: int
    output_tokens: int
    cost_usd: float
    cost_source: str
    note: str = ""
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0

    def validate(self) -> None:
        if self.provider not in PROVIDERS:
            raise ValueError(f"provider must be one of {PROVIDERS}")
        if self.cost_source not in COST_SOURCES:
            raise ValueError(f"cost_source must be one of {COST_SOURCES}")
        if "," in self.note or "\n" in self.note:
            raise ValueError("note must not contain commas or newlines")


def ensure_header(path: Path) -> None:
    if not path.exists() or path.stat().st_size == 0:
        path.write_text(",".join(HEADER) + "\n")
        return
    first = path.read_text().splitlines()[0]
    if first.split(",") != HEADER:
        raise ValueError(f"{path} has an unexpected header: {first}")


def append_row(row: Row, path: Path = DEFAULT_LEDGER) -> None:
    row.validate()
    ensure_header(path)
    values = [
        utc_now().strftime("%Y-%m-%dT%H:%M:%SZ"),
        PROJECT,
        row.script,
        row.provider,
        row.model,
        row.calls,
        row.input_tokens,
        row.output_tokens,
        row.cache_read_tokens,
        row.cache_write_tokens,
        f"{row.cost_usd:.6f}",
        row.cost_source,
        row.note,
    ]
    with path.open("a", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow(values)


def read_rows(path: Path = DEFAULT_LEDGER) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def totals(path: Path = DEFAULT_LEDGER) -> dict[str, float]:
    out = {p: 0.0 for p in PROVIDERS}
    for r in read_rows(path):
        out[r["provider"]] = out.get(r["provider"], 0.0) + float(r["cost_usd"])
    return out


def sub_total(provider: str, model_prefix: str, path: Path = DEFAULT_LEDGER) -> float:
    return sum(
        float(r["cost_usd"])
        for r in read_rows(path)
        if r["provider"] == provider and r["model"].startswith(model_prefix)
    )


def check_cap(provider: str, model: str, planned_usd: float, path: Path = DEFAULT_LEDGER) -> None:
    """Raise CapExceeded if spent + planned would exceed the provider cap or the sub-cap."""
    if provider not in CAPS:
        raise ValueError(f"unknown provider {provider!r}")
    spent = totals(path)[provider]
    cap = CAPS[provider]
    if spent + planned_usd > cap:
        msg = f"{provider}: spent ${spent:.4f} + planned ${planned_usd:.4f} > cap ${cap:.2f}"
        raise CapExceeded(msg)
    for (prov, prefix), sub_cap in SUB_CAPS.items():
        if prov == provider and model.startswith(prefix):
            sub = sub_total(prov, prefix, path)
            if sub + planned_usd > sub_cap:
                raise CapExceeded(
                    f"{provider} {prefix}*: spent ${sub:.4f} + planned ${planned_usd:.4f}"
                    f" > sub-cap ${sub_cap:.2f}"
                )
