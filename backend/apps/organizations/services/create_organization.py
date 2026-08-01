"""Create an organization, seed its system roles, and make the creator the owner."""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from shared.exceptions import ValidationError

from ..enums import MembershipStatus
from ..models import Membership, Organization, Role
from ..permissions_registry import (
    DEFAULT_ROLE_PERMISSIONS,
    OWNER,
    SYSTEM_ROLE_LABELS,
)


@dataclass(frozen=True)
class CreateOrganizationCommand:
    name: str
    owner_id: UUID
    trade_type: str = "other"
    slug: str | None = None


def _unique_slug(base: str) -> str:
    slug = slugify(base)[:70] or "org"
    candidate = slug
    suffix = 2
    while Organization.objects.filter(slug=candidate).exists():
        candidate = f"{slug}-{suffix}"
        suffix += 1
    return candidate


def seed_system_roles(organization: Organization) -> dict[str, Role]:
    """Create the standard system roles for an organization."""
    roles: dict[str, Role] = {}
    for slug, permissions in DEFAULT_ROLE_PERMISSIONS.items():
        roles[slug] = Role.objects.create(
            organization=organization,
            slug=slug,
            name=SYSTEM_ROLE_LABELS[slug],
            permissions=sorted(permissions),
            is_system=True,
        )
    return roles


@transaction.atomic
def create_organization(command: CreateOrganizationCommand) -> Organization:
    if not command.name.strip():
        raise ValidationError("Organization name is required.")

    organization = Organization.objects.create(
        name=command.name.strip(),
        slug=command.slug or _unique_slug(command.name),
        trade_type=command.trade_type,
    )

    roles = seed_system_roles(organization)

    Membership.objects.create(
        organization=organization,
        user_id=command.owner_id,
        role=roles[OWNER],
        status=MembershipStatus.ACTIVE,
        joined_at=timezone.now(),
    )

    return organization
