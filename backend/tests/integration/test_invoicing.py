"""PAY-1: invoice creation from a quote + paid-webhook handling."""
from decimal import Decimal

import pytest

from apps.customers.models import Customer
from apps.invoicing.models import Invoice
from apps.invoicing.services import create_invoice_from_quote, mark_paid_by_session
from apps.quotes.models import Quote, QuoteStatus

pytestmark = pytest.mark.django_db


def test_invoice_from_quote_and_mark_paid(make_user, make_org):
    org = make_org(make_user())
    customer = Customer.objects.create(organization=org, name="Jane", email="jane@x.com")
    quote = Quote.objects.create(organization=org, customer=customer, status=QuoteStatus.APPROVED, total=Decimal("250.00"))

    invoice = create_invoice_from_quote(organization_id=org.id, quote_id=quote.id)
    assert invoice.amount == Decimal("250.00")
    assert invoice.number.startswith("INV-")
    assert invoice.status == Invoice.DRAFT

    # Simulate the Stripe checkout.session.completed webhook.
    invoice.stripe_session_id = "cs_test_123"
    invoice.save(update_fields=["stripe_session_id"])
    mark_paid_by_session("cs_test_123")

    invoice.refresh_from_db()
    assert invoice.status == Invoice.PAID and invoice.paid_at is not None


def test_zero_total_quote_cannot_be_invoiced(make_user, make_org):
    from shared.exceptions import ValidationError

    org = make_org(make_user())
    customer = Customer.objects.create(organization=org, name="Jane", email="jane@x.com")
    quote = Quote.objects.create(organization=org, customer=customer, status=QuoteStatus.APPROVED, total=Decimal("0"))
    with pytest.raises(ValidationError):
        create_invoice_from_quote(organization_id=org.id, quote_id=quote.id)
