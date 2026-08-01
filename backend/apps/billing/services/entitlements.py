"""Server-side plan enforcement.

Entitlement checks run in the domain services, not the UI, so hiding a button never
grants access. An organization with no subscription falls back to trial limits.
"""
from __future__ import annotations

from dataclasses import dataclass

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from shared.exceptions import EntitlementError

from ..models import Subscription, UsageRecord
from ..plans import TRIAL_LIMITS

INSPECTIONS_METRIC = "inspections_created"


@dataclass(frozen=True)
class Limits:
    max_users: int
    max_inspections_per_month: int
    features: list


def get_limits(organization) -> Limits:
    sub = (
        Subscription.objects.select_related("plan")
        .filter(organization=organization)
        .first()
    )
    if sub is None or not sub.is_current:
        return Limits(
            max_users=TRIAL_LIMITS["max_users"],
            max_inspections_per_month=TRIAL_LIMITS["max_inspections_per_month"],
            features=list(TRIAL_LIMITS["features"]),
        )
    return Limits(
        max_users=sub.plan.max_users,
        max_inspections_per_month=sub.plan.max_inspections_per_month,
        features=list(sub.plan.features or []),
    )


def has_feature(organization, feature: str) -> bool:
    return feature in get_limits(organization).features


def require_feature(organization, feature: str) -> None:
    if not has_feature(organization, feature):
        raise EntitlementError(f"Your plan does not include '{feature}'.")


def _current_period() -> str:
    return timezone.now().strftime("%Y-%m")


def check_can_invite_member(organization) -> None:
    from apps.organizations.models import Membership

    limits = get_limits(organization)
    active = Membership.objects.filter(
        organization=organization, status="active"
    ).count()
    # An invite consumes a seat too; block when already at capacity.
    if active >= limits.max_users:
        raise EntitlementError(
            f"Your plan allows up to {limits.max_users} members."
        )


def check_can_create_inspection(organization) -> None:
    """Read-only pre-check (e.g. for UI). The authoritative gate is
    ``reserve_inspection_slot`` which is atomic."""
    limits = get_limits(organization)
    record = UsageRecord.objects.filter(
        organization=organization, metric=INSPECTIONS_METRIC, period=_current_period()
    ).first()
    used = record.count if record else 0
    if used >= limits.max_inspections_per_month:
        raise EntitlementError(
            f"Your plan allows {limits.max_inspections_per_month} inspections per month."
        )


@transaction.atomic
def reserve_inspection_slot(organization) -> None:
    """HSI-13: atomically check the monthly limit and consume a slot.

    Locks the usage row so concurrent creates can't both pass the check and
    overshoot the plan cap. Raises EntitlementError if the limit is reached.
    """
    limits = get_limits(organization)
    period = _current_period()
    record, _ = UsageRecord.objects.get_or_create(
        organization=organization, metric=INSPECTIONS_METRIC, period=period
    )
    record = UsageRecord.objects.select_for_update().get(pk=record.pk)
    if record.count >= limits.max_inspections_per_month:
        raise EntitlementError(
            f"Your plan allows {limits.max_inspections_per_month} inspections per month."
        )
    record.count += 1
    record.save(update_fields=["count"])


# Backwards-compatible alias; increments without a lock (kept for callers that
# already gated with check_can_create_inspection). Prefer reserve_inspection_slot.
@transaction.atomic
def record_inspection_created(organization) -> None:
    period = _current_period()
    record, created = UsageRecord.objects.get_or_create(
        organization=organization, metric=INSPECTIONS_METRIC, period=period,
        defaults={"count": 1},
    )
    if not created:
        UsageRecord.objects.filter(pk=record.pk).update(count=F("count") + 1)
