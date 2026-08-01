"""Read-side queries for the organizations domain."""
from __future__ import annotations

from uuid import UUID

from .models import Membership, Organization


def get_active_membership(*, user, organization_id: UUID | str) -> Membership | None:
    """Return the user's active membership in an organization, or None.

    This is the single source of truth for "does this user belong to this tenant".
    """
    if not getattr(user, "is_authenticated", False):
        return None
    return (
        Membership.objects.select_related("role", "organization")
        .filter(user=user, organization_id=organization_id, status="active")
        .first()
    )


def get_membership_by_slug(*, user, slug: str) -> Membership | None:
    if not getattr(user, "is_authenticated", False):
        return None
    return (
        Membership.objects.select_related("role", "organization")
        .filter(user=user, organization__slug=slug, status="active")
        .first()
    )


def list_user_organizations(*, user) -> list[Organization]:
    if not getattr(user, "is_authenticated", False):
        return []
    return list(
        Organization.objects.filter(
            memberships__user=user, memberships__status="active"
        ).distinct()
    )
