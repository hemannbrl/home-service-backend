"""Rough cost accounting for AI calls.

Prices are approximate USD per 1M tokens and only need to be good enough for
per-org budgeting and spotting runaway usage — not for billing. Unknown models
cost 0 (the fake provider, or a model we haven't priced yet).
"""
from __future__ import annotations

# (prompt_per_1m, completion_per_1m) in USD.
_PRICES: dict[str, tuple[float, float]] = {
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
}


def estimate_cost_cents(model: str, prompt_tokens: int, completion_tokens: int) -> int:
    prompt_per_m, completion_per_m = _PRICES.get(model, (0.0, 0.0))
    dollars = (prompt_tokens * prompt_per_m + completion_tokens * completion_per_m) / 1_000_000
    return round(dollars * 100)
