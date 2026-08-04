"""Per-org AI spend accounting and enforcement.

Spend is derived from the audit trail — the sum of ``AIRequest.cost_cents`` for the
current calendar month — so there's no separate counter to keep in sync.
"""
from __future__ import annotations

from uuid import UUID

from django.db.models import Count, Q, Sum
from django.utils import timezone

from shared.exceptions import ConflictError

from .models import AIRequest, OrgAISettings


def ai_usage_stats(organization_id: UUID) -> dict:
    """AI usage + a draft-quality signal: how often accepted drafts were edited
    first (a high edit rate means the drafts need prompt work)."""
    qs = AIRequest.objects.filter(organization_id=organization_id)
    total = qs.count()
    accepted = qs.filter(accepted=True).count()
    edited = qs.filter(was_edited=True).count()
    by_kind = [
        {"kind": row["kind"], "count": row["count"], "edited": row["edited"]}
        for row in qs.values("kind").annotate(
            count=Count("id"), edited=Count("id", filter=Q(was_edited=True))
        ).order_by("-count")
    ]
    return {
        "total": total,
        "accepted": accepted,
        "edited": edited,
        "accept_rate": round(accepted / total * 100) if total else 0,
        "edit_rate": round(edited / accepted * 100) if accepted else 0,
        "spend_this_month_cents": spend_this_month_cents(organization_id),
        "by_kind": by_kind,
    }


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
