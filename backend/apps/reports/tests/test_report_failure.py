"""HSI-19: a failed auto-generation records a FAILED report, not silence."""
import pytest

from apps.inspections.events import inspection_published
from apps.reports.models import Report, ReportStatus

pytestmark = pytest.mark.django_db


def test_publish_failure_records_failed_report(approved_inspection, monkeypatch):
    _owner, org, inspection = approved_inspection
    from apps.reports import signals

    def boom(command):
        raise RuntimeError("render boom")

    monkeypatch.setattr(signals, "generate_report", boom)

    inspection.status = "published"
    inspection.save(update_fields=["status"])
    inspection_published.send(sender=type(inspection), inspection_id=inspection.id)

    failed = Report.objects.filter(inspection=inspection, status=ReportStatus.FAILED).first()
    assert failed is not None
    assert "render boom" in failed.generation_error
