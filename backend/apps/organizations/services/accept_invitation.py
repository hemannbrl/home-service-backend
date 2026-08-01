"""Accept a membership invitation: set a password and activate (HSI-14)."""
from __future__ import annotations

from dataclasses import dataclass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone

from shared.exceptions import ConflictError, NotFound, ValidationError
from shared.tokens import hash_token

from ..enums import MembershipStatus
from ..models import Membership


@dataclass(frozen=True)
class AcceptInvitationCommand:
    token: str
    password: str
    full_name: str = ""


@transaction.atomic
def accept_invitation(command: AcceptInvitationCommand) -> Membership:
    if not command.token:
        raise NotFound("Invitation not found.")

    membership = (
        Membership.objects.select_for_update()
        .select_related("user", "organization")
        .filter(invite_token_hash=hash_token(command.token))
        .first()
    )
    if membership is None or membership.status != MembershipStatus.INVITED:
        raise NotFound("Invitation not found.")
    if membership.invite_expires_at and membership.invite_expires_at < timezone.now():
        raise ConflictError("This invitation has expired.")

    try:
        validate_password(command.password, user=membership.user)
    except DjangoValidationError as exc:
        raise ValidationError(" ".join(exc.messages)) from exc

    user = membership.user
    user.set_password(command.password)
    if command.full_name and not user.full_name:
        user.full_name = command.full_name
    user.is_active = True
    user.save(update_fields=["password", "full_name", "is_active"])

    membership.status = MembershipStatus.ACTIVE
    membership.joined_at = timezone.now()
    membership.invite_token_hash = ""  # single use
    membership.invite_expires_at = None
    membership.save(
        update_fields=["status", "joined_at", "invite_token_hash", "invite_expires_at", "updated_at"]
    )
    return membership
