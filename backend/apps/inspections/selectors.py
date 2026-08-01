"""Read-side queries for inspections."""
from __future__ import annotations

from uuid import UUID

from django.db.models import QuerySet

from .models import Inspection


def list_inspections(
    *, organization, status: str | None = None, assigned_to_id: UUID | None = None,
    customer_id: UUID | None = None, scheduled_from=None, scheduled_to=None,
    order: str | None = None,
) -> QuerySet[Inspection]:
    qs = Inspection.objects.filter(organization=organization).select_related(
        "property", "customer", "template_version", "assigned_to"
    )
    if status:
        qs = qs.filter(status=status)
    if assigned_to_id:
        qs = qs.filter(assigned_to_id=assigned_to_id)
    if customer_id:
        qs = qs.filter(customer_id=customer_id)
    if scheduled_from:
        qs = qs.filter(scheduled_at__gte=scheduled_from)
    if scheduled_to:
        qs = qs.filter(scheduled_at__lte=scheduled_to)
    if order:
        qs = qs.order_by(order)
    return qs


def get_inspection(*, organization, inspection_id: UUID) -> Inspection | None:
    return (
        Inspection.objects.filter(organization=organization, id=inspection_id)
        .select_related("property", "customer", "template_version", "assigned_to")
        .prefetch_related("responses", "findings")
        .first()
    )
