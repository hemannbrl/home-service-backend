"""Per-org AI spend accounting and enforcement.

Spend is derived from the audit trail — the sum of ``AIRequest.cost_cents`` for the
current calendar month — so there's no separate counter to keep in sync.
"""
from __future__ import annotations

from uuid import UUID

from django.db.models import Sum
from django.utils import timezone

from shared.exceptions import ConflictError

from .models import AIRequest, OrgAISettings


def spend_this_month_cents(organization_id: UUID) -> int:
    start = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    total = (
        AIRequest.objects.filter(organization_id=organization_id, created_at__gte=start)
        .aggregate(s=Sum("cost_cents"))["s"]
    )
    return total or 0


def enforce_budget(organization_id: UUID) -> None:
    """Raise if AI is disabled for the org or the monthly budget is exhausted.

    No settings row => defaults (enabled, unlimited), so nothing is enforced.
    """
    settings = OrgAISettings.objects.filter(organization_id=organization_id).first()
    if settings is None:
        return
    if not settings.enabled:
        raise ConflictError("AI features are turned off for this organization.")
    if settings.monthly_budget_cents and spend_this_month_cents(organization_id) >= settings.monthly_budget_cents:
        raise ConflictError("This organization has reached its monthly AI budget.")
