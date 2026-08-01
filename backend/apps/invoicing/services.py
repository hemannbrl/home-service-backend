"""PAY-1: invoice a customer and collect payment via Stripe Checkout."""
from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from shared.exceptions import NotFound, ValidationError

from .models import Invoice


def _next_number(organization_id: UUID) -> str:
    from apps.organizations.sequences import next_sequence_value

    return f"INV-{next_sequence_value(organization_id=organization_id, key='invoice'):06d}"


@transaction.atomic
def create_invoice_from_quote(*, organization_id: UUID, quote_id: UUID) -> Invoice:
    from apps.quotes.models import Quote

    quote = Quote.objects.select_related("customer").filter(id=quote_id, organization_id=organization_id).first()
    if quote is None:
        raise NotFound("Quote not found.")
    if Decimal(quote.total or 0) <= 0:
        raise ValidationError("Quote total must be greater than zero to invoice.")
    return Invoice.objects.create(
        organization_id=organization_id, customer=quote.customer, quote=quote,
        number=_next_number(organization_id), amount=quote.total, currency=(quote.currency or "usd").lower(),
    )


def create_checkout(*, invoice: Invoice) -> Invoice:
    """Create a Stripe Checkout Session and store its hosted URL. Requires
    STRIPE_SECRET_KEY; raises a clear error if Stripe isn't configured."""
    if not getattr(settings, "STRIPE_SECRET_KEY", ""):
        raise ValidationError("Stripe is not configured. Set STRIPE_SECRET_KEY to collect payments.")
    import stripe

    stripe.api_key = settings.STRIPE_SECRET_KEY
    session = stripe.checkout.Session.create(
        mode="payment",
        success_url=f"{settings.PUBLIC_APP_URL}/pay/success",
        cancel_url=f"{settings.PUBLIC_APP_URL}/pay/cancel",
        customer_email=getattr(invoice.customer, "email", "") or None,
        line_items=[{
            "quantity": 1,
            "price_data": {
                "currency": invoice.currency,
                "unit_amount": int(Decimal(invoice.amount) * 100),
                "product_data": {"name": f"Invoice {invoice.number}"},
            },
        }],
        metadata={"invoice_id": str(invoice.id)},
    )
    invoice.stripe_session_id = session["id"]
    invoice.checkout_url = session["url"]
    invoice.status = Invoice.SENT
    invoice.save(update_fields=["stripe_session_id", "checkout_url", "status", "updated_at"])
    return invoice


def mark_paid_by_session(session_id: str) -> None:
    invoice = Invoice.objects.filter(stripe_session_id=session_id).first()
    if invoice is None or invoice.status == Invoice.PAID:
        return
    invoice.status = Invoice.PAID
    invoice.paid_at = timezone.now()
    invoice.save(update_fields=["status", "paid_at", "updated_at"])
