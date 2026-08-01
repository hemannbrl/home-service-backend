"""Two-way report messaging between the inspector and the client.

The client sends messages from the public report portal; the inspector replies
from the app. Each inspector reply emails the client a fresh link to the report
(where the whole thread lives), so the conversation can continue back and forth.
"""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from django.conf import settings
from django.db import transaction

from shared.events import record_event
from shared.exceptions import NotFound

from ..models import Report, ReportComment, ReportStatus


def latest_published_report(*, inspection_id, organization_id) -> Report | None:
    return (
        Report.objects.select_related("inspection__customer")
        .filter(
            organization_id=organization_id,
            inspection_id=inspection_id,
            status=ReportStatus.PUBLISHED,
        )
        .order_by("-version")
        .first()
    )


@dataclass(frozen=True)
class InspectorReplyCommand:
    inspection_id: UUID
    organization_id: UUID
    author_name: str
    body: str


@transaction.atomic
def post_inspector_reply(command: InspectorReplyCommand) -> ReportComment:
    report = latest_published_report(
        inspection_id=command.inspection_id, organization_id=command.organization_id
    )
    if report is None:
        raise NotFound("No published report to reply on.")

    comment = ReportComment.objects.create(
        report=report,
        author_name=command.author_name or "Inspector",
        body=command.body,
        author_role=ReportComment.INSPECTOR,
    )

    # BUG-3: do NOT rotate the report's public token here — doing so would 404 every
    # link the client already received (original report email, open tabs). The
    # original public link stays valid; the reply notification points at the portal,
    # where the client sees the full conversation and can respond.
    customer_email = getattr(report.inspection.customer, "email", "")
    if customer_email:
        record_event(
            event_type="report.message",
            payload={
                "recipient_email": customer_email,
                "portal_url": settings.PORTAL_BASE_URL,
                "message": command.body,
                "reference": report.inspection.reference,
            },
            organization_id=command.organization_id,
        )
    return comment
