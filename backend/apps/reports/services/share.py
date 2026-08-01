"""INSP-2: share a report with an agent."""
from __future__ import annotations

from uuid import UUID

from django.conf import settings
from django.db import transaction

from shared.events import record_event
from shared.exceptions import NotFound, ValidationError
from shared.tokens import generate_token, hash_token

from ..models import Report, ReportShare


@transaction.atomic
def share_report(*, report_id: UUID, organization_id: UUID, name: str, email: str) -> ReportShare:
    report = Report.objects.select_related("inspection").filter(
        id=report_id, organization_id=organization_id
    ).first()
    if report is None:
        raise NotFound("Report not found.")
    email = (email or "").strip().lower()
    if not email:
        raise ValidationError("An email is required to share.")

    token = generate_token()
    share = ReportShare.objects.create(
        report=report, name=(name or "").strip()[:255], email=email, token_hash=hash_token(token)
    )
    record_event(
        event_type="report.shared",
        payload={
            "recipient_email": email,
            "public_url": f"{settings.PUBLIC_REPORT_BASE_URL}/{token}/",
            "reference": report.inspection.reference,
        },
        organization_id=organization_id,
    )
    return share
