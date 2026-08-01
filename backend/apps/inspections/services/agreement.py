"""PAY-3: pre-inspection service agreements with e-signature."""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from shared.events import record_event
from shared.exceptions import NotFound, ValidationError
from shared.tokens import generate_token, hash_token

from ..models import Inspection, InspectionAgreement

DEFAULT_AGREEMENT = (
    "INSPECTION SERVICE AGREEMENT\n\n"
    "This agreement is between {org} (the Inspector) and the Client for a home "
    "inspection at the subject property.\n\n"
    "1. The inspection is a limited, visual examination of the readily accessible "
    "systems and components of the property on the day of the inspection.\n"
    "2. The report is not a warranty or guarantee of any kind, nor a code compliance "
    "inspection.\n"
    "3. The Client agrees to the scope and limitations described above and authorizes "
    "the Inspector to perform the inspection.\n\n"
    "By signing below, the Client acknowledges they have read and agree to these terms."
)


@dataclass(frozen=True)
class RequestAgreementCommand:
    organization_id: UUID
    inspection_id: UUID
    body: str = ""


@transaction.atomic
def request_agreement(command: RequestAgreementCommand) -> tuple[InspectionAgreement, str]:
    inspection = (
        Inspection.objects.select_related("organization", "customer")
        .filter(id=command.inspection_id, organization_id=command.organization_id)
        .first()
    )
    if inspection is None:
        raise NotFound("Inspection not found.")

    body = command.body.strip() or DEFAULT_AGREEMENT.format(org=inspection.organization.name)
    token = generate_token()
    agreement, _ = InspectionAgreement.objects.update_or_create(
        inspection=inspection,
        defaults={"organization_id": command.organization_id, "body": body,
                  "token_hash": hash_token(token), "signer_name": "", "signed_at": None},
    )

    email = getattr(inspection.customer, "email", "")
    if email:
        record_event(
            event_type="agreement.requested",
            payload={"recipient_email": email, "link": f"{settings.PUBLIC_APP_URL}/agreements/{token}",
                     "reference": inspection.reference},
            organization_id=command.organization_id,
        )
    return agreement, token


def resolve_agreement(token: str) -> InspectionAgreement:
    agreement = InspectionAgreement.objects.select_related("organization").filter(
        token_hash=hash_token(token)
    ).first()
    if agreement is None:
        raise NotFound("Agreement not found.")
    return agreement


@transaction.atomic
def sign_agreement(*, token: str, name: str, ip: str | None) -> InspectionAgreement:
    agreement = InspectionAgreement.objects.select_for_update().filter(token_hash=hash_token(token)).first()
    if agreement is None:
        raise NotFound("Agreement not found.")
    if agreement.signed_at is not None:
        return agreement  # idempotent
    if not name.strip():
        raise ValidationError("Please type your name to sign.")
    agreement.signer_name = name.strip()[:255]
    agreement.signer_ip = ip
    agreement.signed_at = timezone.now()
    agreement.save(update_fields=["signer_name", "signer_ip", "signed_at", "updated_at"])
    return agreement
