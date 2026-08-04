import pytest

from apps.reports.models import ReportAccessLog, ReportStatus
from apps.reports.services.generate_report import GenerateReportCommand, generate_report
from apps.reports.services.public_access import resolve_public_report
from apps.reports.services.publish_report import publish_report, revoke_public_access
from apps.reports.tasks import render_report_pdf
from shared.exceptions import ConflictError, NotFound
from shared.storage import get_storage

pytestmark = pytest.mark.django_db


def _ready_report(org, inspection):
    report = generate_report(
        GenerateReportCommand(organization_id=org.id, inspection_id=inspection.id)
    )
    render_report_pdf(str(report.id))  # simulate the worker
    report.refresh_from_db()
    return report


def test_send_to_client_requires_a_reviewed_report(approved_inspection):
    from apps.inspections.services.transitions import InspectionActionCommand, send_to_client
    from apps.reports.services.publish_report import mark_report_reviewed

    _owner, org, inspection = approved_inspection
    report = _ready_report(org, inspection)  # ready but NOT reviewed
    cmd = InspectionActionCommand(inspection_id=inspection.id, organization_id=org.id)

    with pytest.raises(ConflictError):
        send_to_client(cmd)  # blocked — report not reviewed

    mark_report_reviewed(report_id=report.id, organization_id=org.id)
    send_to_client(cmd)  # now allowed
    inspection.refresh_from_db()
    assert inspection.status == "published"


def test_generate_then_render_produces_pdf(approved_inspection):
    _owner, org, inspection = approved_inspection
    report = _ready_report(org, inspection)

    assert report.status == ReportStatus.READY
    assert report.pdf_storage_key
    assert get_storage().exists(report.pdf_storage_key)
    assert "Missing shingles" in report.html_snapshot


def test_can_generate_while_in_progress(approved_inspection):
    # Reports can now be previewed mid-inspection (with current answers + findings).
    _owner, org, inspection = approved_inspection
    inspection.status = "in_progress"
    inspection.save(update_fields=["status"])
    report = generate_report(
        GenerateReportCommand(organization_id=org.id, inspection_id=inspection.id)
    )
    assert report is not None


def test_cannot_generate_for_cancelled(approved_inspection):
    _owner, org, inspection = approved_inspection
    inspection.status = "cancelled"
    inspection.save(update_fields=["status"])
    with pytest.raises(ConflictError):
        generate_report(
            GenerateReportCommand(organization_id=org.id, inspection_id=inspection.id)
        )


def test_publish_mints_working_token(approved_inspection):
    _owner, org, inspection = approved_inspection
    report = _ready_report(org, inspection)

    result = publish_report(report_id=report.id, organization_id=org.id)
    assert result.public_token in result.public_url

    resolved = resolve_public_report(result.public_token)
    assert resolved.id == report.id

    # Only the hash is stored, never the raw token.
    report.refresh_from_db()
    assert report.public_token_hash and report.public_token_hash != result.public_token


def test_wrong_and_revoked_tokens_404(approved_inspection):
    _owner, org, inspection = approved_inspection
    report = _ready_report(org, inspection)
    result = publish_report(report_id=report.id, organization_id=org.id)

    with pytest.raises(NotFound):
        resolve_public_report("not-a-real-token")

    revoke_public_access(report_id=report.id, organization_id=org.id)
    with pytest.raises(NotFound):
        resolve_public_report(result.public_token)


def test_generation_is_idempotent_and_regenerate_bumps_version(approved_inspection):
    _owner, org, inspection = approved_inspection
    r1 = _ready_report(org, inspection)

    # HSI-12: repeat generation returns the existing report, not a new version.
    same = generate_report(
        GenerateReportCommand(organization_id=org.id, inspection_id=inspection.id)
    )
    assert same.id == r1.id

    # Explicit regenerate creates the next version.
    r2 = generate_report(
        GenerateReportCommand(
            organization_id=org.id, inspection_id=inspection.id, regenerate=True
        )
    )
    assert r2.version == r1.version + 1


def test_public_portal_view_and_comment(api_client, approved_inspection):
    _owner, org, inspection = approved_inspection
    report = _ready_report(org, inspection)
    result = publish_report(report_id=report.id, organization_id=org.id)
    token = result.public_token

    resp = api_client.get(f"/api/v1/public/reports/{token}/")
    assert resp.status_code == 200
    assert resp.json()["snapshot_data"]["findings"][0]["title"] == "Missing shingles"

    comment = api_client.post(
        f"/api/v1/public/reports/{token}/comments/",
        {"author_name": "Jane", "body": "Thanks!"},
        format="json",
    )
    assert comment.status_code == 201

    actions = set(ReportAccessLog.objects.filter(report=report).values_list("action", flat=True))
    assert {"view", "comment"} <= actions


def test_public_portal_hides_unpublished(api_client, approved_inspection):
    _owner, org, inspection = approved_inspection
    _ready_report(org, inspection)  # ready but not published
    resp = api_client.get("/api/v1/public/reports/anything/")
    assert resp.status_code == 404
