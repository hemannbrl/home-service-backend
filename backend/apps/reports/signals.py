"""React to inspection lifecycle events by generating a report."""
from __future__ import annotations

import logging

from django.dispatch import receiver

from apps.inspections.events import inspection_published
from apps.inspections.models import Inspection

from .services.generate_report import GenerateReportCommand, generate_report

logger = logging.getLogger(__name__)


@receiver(inspection_published)
def on_inspection_published(sender, inspection_id, **kwargs):
    """Kick off report generation when an inspection is published.

    Report PDF rendering itself runs asynchronously; this only creates the report
    record and enqueues the render.
    """
    inspection = Inspection.objects.filter(id=inspection_id).first()
    if inspection is None:
        return

    # Prefer the report the inspector already generated + reviewed: send THAT one
    # (email + quote) rather than rendering a fresh duplicate. The send-to-client
    # gate guarantees a reviewed report exists on that path; other publish paths
    # fall back to generating one and auto-sending it.
    from django.db import transaction

    from .models import ReportStatus
    from .services.publish_report import latest_reviewable_report
    from .tasks import finalize_report_send

    reviewed = latest_reviewable_report(
        inspection_id=inspection.id, organization_id=inspection.organization_id
    )
    if reviewed is not None and reviewed.status == ReportStatus.READY and reviewed.reviewed_at is not None:
        if not reviewed.auto_send:
            reviewed.auto_send = True
            reviewed.save(update_fields=["auto_send", "updated_at"])
        transaction.on_commit(lambda: finalize_report_send.delay(str(reviewed.id)))
        return

    try:
        generate_report(
            GenerateReportCommand(
                organization_id=inspection.organization_id,
                inspection_id=inspection.id,
                auto_send=True,
            )
        )
    except Exception as exc:  # noqa: BLE001
        # HSI-19: the inspection is already published, so a swallowed error would
        # leave it silently report-less. Persist a FAILED marker so the UI can
        # surface it and offer a retry.
        logger.exception("Auto report generation failed for inspection %s", inspection_id)
        _record_failure(inspection, exc)


def _record_failure(inspection, exc):
    from .models import Report, ReportStatus

    last = Report.objects.filter(inspection=inspection).order_by("-version").first()
    if last is not None and last.status != ReportStatus.FAILED:
        return  # a real report already exists; nothing to mark
    next_version = (last.version + 1) if last else 1
    Report.objects.create(
        organization_id=inspection.organization_id,
        inspection=inspection,
        version=next_version,
        status=ReportStatus.FAILED,
        generation_error=str(exc)[:500],
    )
