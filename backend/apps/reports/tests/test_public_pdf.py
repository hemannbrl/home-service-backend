"""HSI-2: public PDF access is proxied and revocation-aware."""
import pytest

from apps.reports.models import ReportAccessLog
from apps.reports.services.generate_report import GenerateReportCommand, generate_report
from apps.reports.services.publish_report import publish_report, revoke_public_access
from apps.reports.tasks import render_report_pdf

pytestmark = pytest.mark.django_db


def _published(org, inspection):
    report = generate_report(
        GenerateReportCommand(organization_id=org.id, inspection_id=inspection.id)
    )
    render_report_pdf(str(report.id))
    result = publish_report(report_id=report.id, organization_id=org.id)
    return report, result.public_token


def test_pdf_url_is_a_proxy(api_client, approved_inspection):
    _owner, org, inspection = approved_inspection
    _report, token = _published(org, inspection)
    data = api_client.get(f"/api/v1/public/reports/{token}/").json()
    assert data["pdf_url"].endswith(f"/public/reports/{token}/pdf/")


def test_pdf_proxy_redirects_and_logs(api_client, approved_inspection):
    _owner, org, inspection = approved_inspection
    report, token = _published(org, inspection)
    resp = api_client.get(f"/api/v1/public/reports/{token}/pdf/")
    assert resp.status_code == 302
    assert ReportAccessLog.objects.filter(report=report, action="download").exists()


def test_pdf_proxy_404_after_revoke(api_client, approved_inspection):
    _owner, org, inspection = approved_inspection
    report, token = _published(org, inspection)
    revoke_public_access(report_id=report.id, organization_id=org.id)
    resp = api_client.get(f"/api/v1/public/reports/{token}/pdf/")
    assert resp.status_code == 404
