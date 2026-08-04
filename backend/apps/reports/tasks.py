"""Report PDF rendering + send finalization (dedicated queue)."""
from __future__ import annotations

import logging

from celery import shared_task
from django.utils import timezone

from shared.storage import get_storage

from .models import Report, ReportStatus
from .renderers import get_pdf_renderer

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=15)
def render_report_pdf(self, report_id: str):
    report = Report.objects.filter(id=report_id).first()
    if report is None:
        logger.warning("render_report_pdf: report %s missing", report_id)
        return

    try:
        pdf_bytes = get_pdf_renderer().render(html=report.html_snapshot)
        storage_key = f"organizations/{report.organization_id}/reports/{report.id}.pdf"
        get_storage().write_bytes(
            storage_key=storage_key, data=pdf_bytes, content_type="application/pdf"
        )
        report.pdf_storage_key = storage_key
        report.status = ReportStatus.READY
        report.generated_at = timezone.now()
        report.generation_error = ""
        report.save(update_fields=["pdf_storage_key", "status", "generated_at", "generation_error", "updated_at"])
    except Exception as exc:  # noqa: BLE001
        logger.exception("PDF render failed for report %s", report_id)
        report.status = ReportStatus.FAILED
        report.generation_error = str(exc)[:500]
        report.save(update_fields=["status", "generation_error", "updated_at"])
        raise

    # The PDF is durably READY. Hand the send tail (email homeowner + draft quote)
    # to its OWN retried task so a send failure never masks the successful render,
    # and is retried/surfaced rather than swallowed.
    if report.auto_send:
        finalize_report_send.delay(str(report.id))


@shared_task(bind=True, max_retries=5, default_retry_delay=30)
def finalize_report_send(self, report_id: str):
    """Publish the report (email the homeowner via the outbox) and draft a quote.

    This is the "send to client" tail. It is idempotent so retries are safe —
    publish only runs while the report is still an unpublished READY version, and
    quote creation is idempotent per inspection. On error the task retries with
    backoff; once retries are exhausted it fails visibly (Celery failure + the
    celery_task_failed metric) instead of being silently logged and lost.
    """
    from apps.quotes.services.manage_quote import create_quote_from_inspection

    from .services.publish_report import publish_report

    report = Report.objects.filter(id=report_id).first()
    if report is None:
        logger.warning("finalize_report_send: report %s missing", report_id)
        return

    try:
        if report.status == ReportStatus.READY and not report.public_token_hash:
            publish_report(report_id=report.id, organization_id=report.organization_id)
        create_quote_from_inspection(
            organization_id=report.organization_id, inspection_id=report.inspection_id
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception(
            "finalize_report_send failed for report %s (attempt %s/%s)",
            report_id, self.request.retries + 1, self.max_retries,
        )
        raise self.retry(exc=exc) from exc
