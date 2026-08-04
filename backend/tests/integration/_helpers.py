"""Shared helpers for integration tests."""
from apps.reports.services.generate_report import GenerateReportCommand, generate_report
from apps.reports.services.publish_report import mark_report_reviewed
from apps.reports.tasks import render_report_pdf


def review_ready_report(org, inspection):
    """Generate + render + review a report so the inspection can be sent to client.

    Send-to-client now requires a reviewed report; tests that exercise the send
    flow call this first.
    """
    report = generate_report(
        GenerateReportCommand(organization_id=org.id, inspection_id=inspection.id)
    )
    render_report_pdf(str(report.id))
    mark_report_reviewed(report_id=report.id, organization_id=org.id)
    return report
