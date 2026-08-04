"""Revenue-bridge services: suggest a quote from findings, draft a homeowner
narrative, and confirm a suggestion into a real quote.

Prices are never taken from the model — each line item is created against a real
catalog item, so ``add_line_item`` seeds the authoritative price.
"""
from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from apps.quotes.models import CatalogItem, Quote, QuoteStatus
from apps.quotes.services.manage_quote import (
    AddLineItemCommand,
    CreateQuoteCommand,
    add_line_item,
    create_quote,
)
from shared.exceptions import ConflictError, NotFound, ValidationError

from ..actions import get_action
from ..context import build_inspection_context
from ..models import AIRequest, AIRequestKind


def suggest_quote_from_findings(
    *, organization_id: UUID, inspection_id: UUID, requested_by_id: UUID | None = None
) -> AIRequest:
    context = build_inspection_context(
        organization_id=organization_id, inspection_id=inspection_id, with_catalog=True
    )
    return get_action(AIRequestKind.QUOTE_SUGGEST).run(
        context=context, requested_by_id=requested_by_id
    )


def homeowner_narrative(
    *, organization_id: UUID, inspection_id: UUID, requested_by_id: UUID | None = None
) -> AIRequest:
    context = build_inspection_context(organization_id=organization_id, inspection_id=inspection_id)
    return get_action(AIRequestKind.HOMEOWNER_NARRATIVE).run(
        context=context, requested_by_id=requested_by_id
    )


@transaction.atomic
def create_quote_from_ai_request(
    *, request_id: UUID, organization_id: UUID, accepted_by_id: UUID
) -> Quote:
    ai_request = (
        AIRequest.objects.select_for_update()
        .filter(id=request_id, organization_id=organization_id, kind=AIRequestKind.QUOTE_SUGGEST)
        .first()
    )
    if ai_request is None:
        raise NotFound("Quote suggestion not found.")
    inspection = ai_request.inspection
    if inspection is None:
        raise ValidationError("Suggestion is not attached to an inspection.")
    if Quote.objects.filter(
        organization_id=organization_id, inspection_id=inspection.id
    ).exclude(status=QuoteStatus.DECLINED).exists():
        raise ConflictError("A quote already exists for this inspection.")

    quote = create_quote(
        CreateQuoteCommand(
            organization_id=organization_id,
            customer_id=inspection.customer_id,
            inspection_id=inspection.id,
        )
    )

    items = ai_request.output_json.get("line_items", []) or []
    skus = [li.get("catalog_sku") for li in items]
    catalog = {
        c.sku: c
        for c in CatalogItem.objects.filter(organization_id=organization_id, sku__in=skus)
    }
    for li in items:
        item = catalog.get(li.get("catalog_sku"))
        if item is None:
            continue
        add_line_item(
            AddLineItemCommand(
                organization_id=organization_id,
                quote_id=quote.id,
                description=li.get("description") or item.name,
                quantity=Decimal(str(li.get("quantity", 1))),
                finding_id=UUID(li["finding_id"]),
                catalog_item_id=item.id,  # authoritative price comes from the catalog
            )
        )

    ai_request.accepted = True
    ai_request.accepted_by_id = accepted_by_id
    ai_request.accepted_at = timezone.now()
    ai_request.save(update_fields=["accepted", "accepted_by", "accepted_at", "updated_at"])
    return quote
