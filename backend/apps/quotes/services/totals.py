"""Money math for quotes.

All amounts are Decimal and quantized to cents with explicit rounding — never
floats. Totals are always recomputed from line items so a quote can't drift out of
sync with its lines.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

CENTS = Decimal("0.01")


def money(value) -> Decimal:
    return Decimal(value).quantize(CENTS, rounding=ROUND_HALF_UP)


def line_total(*, quantity: Decimal, unit_price: Decimal) -> Decimal:
    return money(Decimal(quantity) * Decimal(unit_price))


def recalculate(quote) -> None:
    """Recompute subtotal, tax, and total from the quote's line items."""
    subtotal = sum((li.line_total for li in quote.line_items.all()), Decimal("0.00"))
    subtotal = money(subtotal)
    tax_amount = money(subtotal * quote.tax_rate)
    quote.subtotal = subtotal
    quote.tax_amount = tax_amount
    quote.total = money(subtotal + tax_amount)
    quote.save(update_fields=["subtotal", "tax_amount", "total", "updated_at"])
