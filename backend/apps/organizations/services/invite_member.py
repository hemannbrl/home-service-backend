"""Invite a user to an organization with a given role."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from shared.events import record_event
from shared.exceptions import ConflictError, NotFound, PermissionDenied, ValidationError
from shared.tokens import generate_token, hash_token

from ..enums import MembershipStatus
from ..models import Membership, Organization, Role

User = get_user_model()


@dataclass(frozen=True)
class InviteMemberCommand:
    organization_id: UUID
    invited_by_id: UUID
    email: str
    role_slug: str


@transaction.atomic
def invite_member(command: InviteMemberCommand) -> Membership:
    organization = Organization.objects.filter(id=command.organization_id).first()
    if organization is None:
        raise NotFound("Organization not found.")

    email = command.email.strip().lower()
    if not email:
        raise ValidationError("Email is required.")

    role = Role.objects.filter(
        organization=organization, slug=command.role_slug
    ).first()
    if role is None:
        raise ValidationError("Unknown role for this organization.")

    # HSI-1: a member may only grant a role whose permissions are a subset of their
    # own. This blocks escalation (e.g. a Manager inviting someone as Owner).
    inviter = (
        Membership.objects.select_related("role")
        .filter(
            organization=organization,
            user_id=command.invited_by_id,
            status=MembershipStatus.ACTIVE,
        )
        .first()
    )
    if inviter is None:
        raise PermissionDenied("Only an active member may invite others.")
    inviter_perms = set(inviter.role.permissions or [])
    target_perms = set(role.permissions or [])
    if not target_perms.issubset(inviter_perms):
        raise PermissionDenied(
            "You cannot grant a role with more permissions than your own."
        )

    # HSI-9: invited users are created inactive (no usable password) until they
    # accept the invitation and set a password.
    user, created = User.objects.get_or_create(
        email=email, defaults={"is_active": False}
    )
    if created:
        user.set_unusable_password()
        user.save(update_fields=["password"])

    if Membership.objects.filter(organization=organization, user=user).exists():
        raise ConflictError("This user is already a member of the organization.")

    from apps.billing.services.entitlements import check_can_invite_member

    check_can_invite_member(organization)

    # HSI-14: mint a single-use, expiring invite token (store only its hash).
    token = generate_token()
    membership = Membership.objects.create(
        organization=organization,
        user=user,
        role=role,
        status=MembershipStatus.INVITED,
        invited_by_id=command.invited_by_id,
        invite_token_hash=hash_token(token),
        invite_expires_at=timezone.now() + timedelta(days=settings.INVITE_TTL_DAYS),
    )

    # HSI-15: deliver the invite via the transactional outbox (the token in the
    # payload is scrubbed by the drainer once the email is sent).
    accept_url = f"{settings.INVITE_ACCEPT_BASE_URL}?token={token}"
    record_event(
        event_type="member.invited",
        payload={
            "membership_id": str(membership.id),
            "recipient_email": email,
            "organization_name": organization.name,
            "accept_url": accept_url,
        },
        organization_id=organization.id,
    )
    return membership
