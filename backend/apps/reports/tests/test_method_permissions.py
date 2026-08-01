"""HSI-36: per-method permission map on TenantAPIView is enforced."""
import pytest

from apps.organizations.models import Membership

pytestmark = pytest.mark.django_db


def test_reports_get_gated_by_report_view_all(api_client, approved_inspection, make_user):
    owner, org, inspection = approved_inspection
    inspector = make_user(email="insp@example.com")  # lacks report.view_all
    Membership.objects.create(
        organization=org, user=inspector, role=org.roles.get(slug="inspector"), status="active"
    )
    url = f"/api/v1/organizations/{org.id}/inspections/{inspection.id}/reports/"

    api_client.force_authenticate(inspector)
    assert api_client.get(url).status_code == 403      # GET needs report.view_all

    api_client.force_authenticate(owner)
    assert api_client.get(url).status_code == 200       # owner has it
