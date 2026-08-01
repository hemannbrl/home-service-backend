"""Report PDF rendering (dedicated queue)."""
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

        # FLOW-4/5: one-click send — publish (email homeowner) and draft a quote.
        if report.auto_send:
            _finalize_send(report)
    except Exception as exc:  # noqa: BLE001
        logger.exception("PDF render failed for report %s", report_id)
        report.status = ReportStatus.FAILED
        report.generation_error = str(exc)[:500]
        report.save(update_fields=["status", "generation_error", "updated_at"])
        raise


def _finalize_send(report):
    """Publish the report (email homeowner) and draft a quote — the send-to-client tail."""
    from apps.quotes.services.manage_quote import create_quote_from_inspection

    from .services.publish_report import publish_report

    try:
        if report.status == ReportStatus.READY and not report.public_token_hash:
            publish_report(report_id=report.id, organization_id=report.organization_id)
        create_quote_from_inspection(
            organization_id=report.organization_id, inspection_id=report.inspection_id
        )
    except Exception:  # noqa: BLE001
        logger.exception("Auto send finalize failed for report %s", report.id)
