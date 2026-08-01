from decimal import Decimal

import pytest

from apps.customers.models import Customer
from apps.quotes.models import CatalogItem, QuoteStatus
from apps.quotes.services.manage_quote import (
    AddLineItemCommand,
    CreateQuoteCommand,
    add_line_item,
    create_quote,
    send_quote,
)
from apps.quotes.services.public_approval import respond_to_quote
from apps.quotes.services.totals import line_total, money
from shared.exceptions import ConflictError, ValidationError

pytestmark = pytest.mark.django_db


def _quote(org):
    customer = Customer.objects.create(organization=org, name="Jane")
    return create_quote(
        CreateQuoteCommand(
            organization_id=org.id, customer_id=customer.id, tax_rate=Decimal("0.0800")
        )
    )


def test_line_total_and_tax_are_decimal_cents(make_user, make_org):
    org = make_org(make_user())
    quote = _quote(org)
    add_line_item(
        AddLineItemCommand(
            organization_id=org.id, quote_id=quote.id, description="Shingle repair",
            quantity=Decimal("3"), unit_price=Decimal("49.99"),
        )
    )
    quote.refresh_from_db()
    assert quote.subtotal == Decimal("149.97")
    assert quote.tax_amount == Decimal("12.00")  # 149.97 * 0.08 = 11.9976 -> 12.00
    assert quote.total == Decimal("161.97")


def test_money_rounds_half_up():
    assert money(Decimal("11.995")) == Decimal("12.00")
    assert line_total(quantity=Decimal("2"), unit_price=Decimal("1.005")) == Decimal("2.01")


def test_catalog_item_seeds_price_and_description(make_user, make_org):
    org = make_org(make_user())
    quote = _quote(org)
    item = CatalogItem.objects.create(
        organization=org, name="Gutter cleaning", unit_price=Decimal("120.00")
    )
    line = add_line_item(
        AddLineItemCommand(
            organization_id=org.id, quote_id=quote.id, description="",
            catalog_item_id=item.id,
        )
    )
    assert line.description == "Gutter cleaning"
    assert line.unit_price == Decimal("120.00")
    assert line.line_total == Decimal("120.00")


def test_negative_price_rejected(make_user, make_org):
    org = make_org(make_user())
    quote = _quote(org)
    with pytest.raises(ValidationError):
        add_line_item(
            AddLineItemCommand(
                organization_id=org.id, quote_id=quote.id, description="Bad",
                quantity=Decimal("1"), unit_price=Decimal("-5.00"),
            )
        )


def test_send_then_customer_approves(make_user, make_org):
    org = make_org(make_user())
    quote = _quote(org)
    add_line_item(
        AddLineItemCommand(
            organization_id=org.id, quote_id=quote.id, description="Repair",
            quantity=Decimal("1"), unit_price=Decimal("100.00"),
        )
    )
    quote, token = send_quote(organization_id=org.id, quote_id=quote.id)
    assert quote.status == QuoteStatus.SENT
    assert quote.public_token_hash and quote.public_token_hash != token

    approved = respond_to_quote(token=token, approve=True)
    assert approved.status == QuoteStatus.APPROVED
    assert approved.approved_at is not None


def test_cannot_send_empty_quote(make_user, make_org):
    org = make_org(make_user())
    quote = _quote(org)
    with pytest.raises(ValidationError):
        send_quote(organization_id=org.id, quote_id=quote.id)


def test_cannot_edit_after_send(make_user, make_org):
    org = make_org(make_user())
    quote = _quote(org)
    add_line_item(
        AddLineItemCommand(
            organization_id=org.id, quote_id=quote.id, description="Repair",
            quantity=Decimal("1"), unit_price=Decimal("100.00"),
        )
    )
    send_quote(organization_id=org.id, quote_id=quote.id)
    with pytest.raises(ConflictError):
        add_line_item(
            AddLineItemCommand(
                organization_id=org.id, quote_id=quote.id, description="Extra",
                quantity=Decimal("1"), unit_price=Decimal("10.00"),
            )
        )
