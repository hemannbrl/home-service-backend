"""Publish a report and mint its public access token."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from shared.events import record_event
from shared.exceptions import ConflictError, NotFound

from ..models import Report, ReportStatus
from ..tokens import generate_token, hash_token

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PublishResult:
    report: Report
    public_token: str
    public_url: str


@transaction.atomic
def publish_report(*, report_id: UUID, organization_id: UUID) -> PublishResult:
    report = (
        Report.objects.select_for_update()
        .select_related("inspection__customer")
        .filter(id=report_id, organization_id=organization_id)
        .first()
    )
    if report is None:
        raise NotFound("Report not found.")
    if report.status == ReportStatus.PUBLISHED:
        raise ConflictError("This report version is already published.")
    if report.status != ReportStatus.READY:
        raise ConflictError("Only a ready report can be published.")

    token = generate_token()
    report.public_token_hash = hash_token(token)
    report.public_expires_at = timezone.now() + timedelta(days=settings.PUBLIC_REPORT_TTL_DAYS)
    report.public_revoked = False
    report.status = ReportStatus.PUBLISHED
    report.published_at = timezone.now()
    report.save(
        update_fields=[
            "public_token_hash", "public_expires_at", "public_revoked",
            "status", "published_at", "updated_at",
        ]
    )

    public_url = f"{settings.PUBLIC_REPORT_BASE_URL}/{token}/"

    # Deliver to the customer via the transactional outbox. The token in the payload
    # is scrubbed by the drainer once the email is sent.
    customer_email = getattr(report.inspection.customer, "email", "")
    if customer_email:
        record_event(
            event_type="report.published",
            payload={
                "report_id": str(report.id),
                "recipient_email": customer_email,
                "public_url": public_url,
            },
            organization_id=organization_id,
        )
    else:
        # No email on file — the report is live via its public link, but nothing was
        # sent. Surface it (activity log + warning) so the inspector shares it manually.
        record_event(
            event_type="report.published_no_recipient",
            payload={"report_id": str(report.id), "public_url": public_url},
            organization_id=organization_id,
        )
        logger.warning(
            "Report %s published but customer has no email — no notification sent.",
            report.id,
        )

    return PublishResult(report=report, public_token=token, public_url=public_url)


@transaction.atomic
def revoke_public_access(*, report_id: UUID, organization_id: UUID) -> Report:
    report = (
        Report.objects.select_for_update()
        .filter(id=report_id, organization_id=organization_id)
        .first()
    )
    if report is None:
        raise NotFound("Report not found.")
    report.public_revoked = True
    report.save(update_fields=["public_revoked", "updated_at"])
    return report


@transaction.atomic
def mark_report_reviewed(*, report_id: UUID, organization_id: UUID, user_id=None) -> Report:
    """Record that the inspector reviewed this report (idempotent)."""
    report = (
        Report.objects.select_for_update()
        .filter(id=report_id, organization_id=organization_id)
        .first()
    )
    if report is None:
        raise NotFound("Report not found.")
    if report.reviewed_at is None:
        report.reviewed_at = timezone.now()
        report.reviewed_by_id = user_id
        report.save(update_fields=["reviewed_at", "reviewed_by", "updated_at"])
    return report


def latest_reviewable_report(*, inspection_id: UUID, organization_id: UUID) -> Report | None:
    """The newest report that could be sent (ready or already published)."""
    return (
        Report.objects.filter(
            inspection_id=inspection_id,
            organization_id=organization_id,
            status__in=[ReportStatus.READY, ReportStatus.PUBLISHED],
        )
        .order_by("-version")
        .first()
    )
