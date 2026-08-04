"""Quote lifecycle services."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from django.db import transaction

from apps.customers.models import Customer
from apps.findings.models import Finding
from apps.inspections.models import Inspection
from shared.exceptions import ConflictError, NotFound, ValidationError

from ..models import CatalogItem, Quote, QuoteLineItem, QuoteStatus
from .totals import line_total, money, recalculate


def _next_number(organization_id: UUID) -> str:
    from apps.organizations.sequences import next_sequence_value

    n = next_sequence_value(organization_id=organization_id, key="quote")
    return f"QUOTE-{n:06d}"


@dataclass(frozen=True)
class CreateQuoteCommand:
    organization_id: UUID
    customer_id: UUID
    inspection_id: UUID | None = None
    tax_rate: Decimal = Decimal("0.0000")
    notes: str = ""


@transaction.atomic
def create_quote(command: CreateQuoteCommand) -> Quote:
    if not Customer.objects.filter(
        id=command.customer_id, organization_id=command.organization_id
    ).exists():
        raise ValidationError("Customer not found in this organization.")

    inspection = None
    if command.inspection_id is not None:
        inspection = Inspection.objects.filter(
            id=command.inspection_id, organization_id=command.organization_id
        ).first()
        if inspection is None:
            raise ValidationError("Inspection not found in this organization.")

    return Quote.objects.create(
        organization_id=command.organization_id,
        customer_id=command.customer_id,
        inspection=inspection,
        number=_next_number(command.organization_id),
        tax_rate=command.tax_rate,
        notes=command.notes,
    )


@dataclass(frozen=True)
class AddLineItemCommand:
    organization_id: UUID
    quote_id: UUID
    description: str
    quantity: Decimal = Decimal("1")
    unit_price: Decimal = Decimal("0.00")
    finding_id: UUID | None = None
    catalog_item_id: UUID | None = None


@transaction.atomic
def add_line_item(command: AddLineItemCommand) -> QuoteLineItem:
    quote = _editable_quote(command.quote_id, command.organization_id)

    description = command.description
    unit_price = command.unit_price
    quantity = command.quantity

    catalog_item = None
    if command.catalog_item_id is not None:
        catalog_item = CatalogItem.objects.filter(
            id=command.catalog_item_id, organization_id=command.organization_id
        ).first()
        if catalog_item is None:
            raise ValidationError("Catalog item not found in this organization.")
        # Catalog item seeds price/description when not overridden.
        if not description:
            description = catalog_item.name
        if unit_price == Decimal("0.00"):
            unit_price = catalog_item.unit_price

    finding = None
    if command.finding_id is not None:
        finding = Finding.objects.filter(
            id=command.finding_id, organization_id=command.organization_id
        ).first()
        if finding is None:
            raise ValidationError("Finding not found in this organization.")

    if not description:
        raise ValidationError("Line item description is required.")
    if quantity < 0 or unit_price < 0:
        raise ValidationError("Quantity and unit price must be non-negative.")

    order = quote.line_items.count()
    item = QuoteLineItem.objects.create(
        quote=quote,
        finding=finding,
        catalog_item=catalog_item,
        description=description,
        quantity=quantity,
        unit_price=money(unit_price),
        line_total=line_total(quantity=quantity, unit_price=unit_price),
        display_order=order,
    )
    recalculate(quote)
    return item


@transaction.atomic
def set_quote_tax_rate(*, organization_id: UUID, quote_id: UUID, tax_rate: Decimal) -> Quote:
    """Update the tax rate on a draft quote and recompute totals."""
    quote = _editable_quote(quote_id, organization_id)
    if tax_rate < Decimal("0") or tax_rate > Decimal("1"):
        raise ValidationError("Tax rate must be between 0 and 1.")
    quote.tax_rate = tax_rate
    quote.save(update_fields=["tax_rate", "updated_at"])
    recalculate(quote)
    return quote


@transaction.atomic
def remove_line_item(*, organization_id: UUID, quote_id: UUID, line_item_id: UUID) -> Quote:
    quote = _editable_quote(quote_id, organization_id)
    deleted, _ = QuoteLineItem.objects.filter(id=line_item_id, quote=quote).delete()
    if not deleted:
        raise NotFound("Line item not found.")
    recalculate(quote)
    return quote


@transaction.atomic
def send_quote(*, organization_id: UUID, quote_id: UUID) -> tuple[Quote, str]:
    from django.conf import settings

    from shared.events import record_event

    from ..tokens import generate_token, hash_token

    quote = Quote.objects.select_for_update().select_related("customer").filter(
        id=quote_id, organization_id=organization_id
    ).first()
    if quote is None:
        raise NotFound("Quote not found.")
    # BUG-5: only a DRAFT can be sent. Re-sending a SENT quote used to rotate the
    # token and dead-link the URL the customer already has.
    if quote.status != QuoteStatus.DRAFT:
        raise ConflictError("This quote has already been sent.")
    if not quote.line_items.exists():
        raise ValidationError("Cannot send a quote with no line items.")

    token = generate_token()
    quote.public_token_hash = hash_token(token)
    quote.status = QuoteStatus.SENT
    quote.save(update_fields=["public_token_hash", "status", "updated_at"])

    # FLOW-6: email the homeowner the approval link.
    public_url = f"{settings.PUBLIC_QUOTE_BASE_URL}/{token}/"
    if quote.customer.email:
        record_event(
            event_type="quote.sent",
            payload={"recipient_email": quote.customer.email, "public_url": public_url, "number": quote.number},
            organization_id=organization_id,
        )
    return quote, token


def _locked_quote(quote_id: UUID, organization_id: UUID) -> Quote:
    quote = (
        Quote.objects.select_for_update()
        .filter(id=quote_id, organization_id=organization_id)
        .first()
    )
    if quote is None:
        raise NotFound("Quote not found.")
    return quote


def _editable_quote(quote_id: UUID, organization_id: UUID) -> Quote:
    quote = _locked_quote(quote_id, organization_id)
    if quote.status not in (QuoteStatus.DRAFT,):
        raise ConflictError("Only draft quotes can be edited.")
    return quote


@transaction.atomic
def create_quote_from_inspection(*, organization_id: UUID, inspection_id: UUID) -> Quote:
    """FLOW-5: draft a quote for an inspection's customer, seeded from findings.

    Idempotent per inspection — returns the existing quote if one was already made.
    """
    inspection = Inspection.objects.filter(
        id=inspection_id, organization_id=organization_id
    ).select_related("customer").prefetch_related("findings").first()
    if inspection is None:
        raise NotFound("Inspection not found.")

    existing = Quote.objects.filter(inspection=inspection).first()
    if existing is not None:
        return existing

    quote = Quote.objects.create(
        organization_id=organization_id,
        customer=inspection.customer,
        inspection=inspection,
        number=_next_number(organization_id),
    )
    for i, finding in enumerate(inspection.findings.all()):
        description = finding.recommended_action or finding.title
        QuoteLineItem.objects.create(
            quote=quote,
            finding=finding,
            description=description[:255],
            quantity=Decimal("1"),
            unit_price=Decimal("0.00"),
            line_total=Decimal("0.00"),
            display_order=i,
        )
    return quote
