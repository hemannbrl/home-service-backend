"""Customer-facing quote approval via public token."""
from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from shared.exceptions import ConflictError, NotFound

from ..models import Quote, QuoteStatus
from ..tokens import hash_token


def resolve_public_quote(token: str) -> Quote:
    if not token:
        raise NotFound("Quote not found.")
    quote = Quote.objects.filter(public_token_hash=hash_token(token)).first()
    if quote is None or quote.status not in (
        QuoteStatus.SENT, QuoteStatus.APPROVED, QuoteStatus.DECLINED
    ):
        raise NotFound("Quote not found.")
    return quote


@transaction.atomic
def respond_to_quote(*, token: str, approve: bool) -> Quote:
    quote = (
        Quote.objects.select_for_update()
        .filter(public_token_hash=hash_token(token))
        .first()
    )
    if quote is None:
        raise NotFound("Quote not found.")
    if quote.status != QuoteStatus.SENT:
        raise ConflictError("This quote can no longer be responded to.")

    fields = ["status", "updated_at"]
    if approve:
        quote.status = QuoteStatus.APPROVED
        quote.approved_at = timezone.now()
        fields.append("approved_at")
    else:
        quote.status = QuoteStatus.DECLINED
    quote.save(update_fields=fields)
    return quote
