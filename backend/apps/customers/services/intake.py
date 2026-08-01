"""Homeowner intake: request → homeowner self-fills → customer + property created."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from shared.events import record_event
from shared.exceptions import NotFound, ValidationError
from shared.tokens import generate_token, hash_token

from ..models import Customer, IntakeRequest, IntakeStatus


@dataclass(frozen=True)
class CreateIntakeCommand:
    organization_id: UUID
    recipient_email: str
    message: str = ""


@transaction.atomic
def create_intake_request(command: CreateIntakeCommand) -> IntakeRequest:
    email = command.recipient_email.strip().lower()
    if not email:
        raise ValidationError("Recipient email is required.")

    # By default the intake link never expires — it stays available until the
    # homeowner fills it once. Set INTAKE_TTL_DAYS > 0 to impose an expiry.
    ttl = getattr(settings, "INTAKE_TTL_DAYS", 0)
    expires_at = timezone.now() + timedelta(days=ttl) if ttl and ttl > 0 else None

    token = generate_token()
    intake = IntakeRequest.objects.create(
        organization_id=command.organization_id,
        recipient_email=email,
        message=command.message,
        token_hash=hash_token(token),
        status=IntakeStatus.PENDING,
        expires_at=expires_at,
    )

    link = f"{settings.INTAKE_BASE_URL}/{token}"
    record_event(
        event_type="intake.requested",
        payload={"recipient_email": email, "link": link, "message": command.message},
        organization_id=command.organization_id,
    )
    return intake


def resolve_intake(token: str) -> IntakeRequest:
    if not token:
        raise NotFound("Intake request not found.")
    intake = IntakeRequest.objects.select_related("organization").filter(
        token_hash=hash_token(token)
    ).first()
    if intake is None:
        raise NotFound("Intake request not found.")
    if intake.status != IntakeStatus.PENDING:
        raise NotFound("This request has already been completed.")
    if intake.expires_at and intake.expires_at < timezone.now():
        raise NotFound("This request has expired.")
    return intake


@dataclass(frozen=True)
class SubmitIntakeCommand:
    token: str
    name: str
    email: str = ""
    phone: str = ""
    address_line1: str = ""
    city: str = ""
    state: str = ""
    postal_code: str = ""
    property_type: str = "single_family"
    notes: str = ""
    preferred_at: object = None


@transaction.atomic
def submit_intake(command: SubmitIntakeCommand) -> IntakeRequest:
    from apps.properties.models import Property

    intake = (
        IntakeRequest.objects.select_for_update()
        .filter(token_hash=hash_token(command.token), status=IntakeStatus.PENDING)
        .first()
    )
    if intake is None:
        raise NotFound("Intake request not found.")
    if not command.name.strip():
        raise ValidationError("Name is required.")
    if not command.address_line1.strip():
        raise ValidationError("Property address is required.")

    customer = Customer.objects.create(
        organization_id=intake.organization_id,
        name=command.name.strip(),
        email=command.email.strip().lower() or intake.recipient_email,
        phone=command.phone.strip(),
        notes=command.notes,
    )
    prop = Property.objects.create(
        organization_id=intake.organization_id,
        customer=customer,
        address_line1=command.address_line1.strip(),
        city=command.city.strip(),
        state=command.state.strip(),
        postal_code=command.postal_code.strip(),
        property_type=command.property_type or "single_family",
    )

    intake.status = IntakeStatus.COMPLETED
    intake.customer = customer
    intake.property = prop
    intake.preferred_at = command.preferred_at or None
    intake.save(update_fields=["status", "customer", "property", "preferred_at", "updated_at"])
    return intake
