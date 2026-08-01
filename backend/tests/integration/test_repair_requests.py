"""INSP-1: buyer/agent repair request list built from a public report."""
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.customers.models import Customer
from apps.inspection_templates.services.manage_template import (
    CreateTemplateCommand,
    create_template,
    publish_version,
)
from apps.inspections.services.create_inspection import (
    CreateInspectionCommand,
    create_inspection,
)
from apps.properties.models import Property
from apps.reports.models import Report, ReportStatus
from apps.reports.tokens import generate_token, hash_token

pytestmark = pytest.mark.django_db

SCHEMA = {"sections": [{"key": "s", "title": "S", "fields": [{"key": "ok", "type": "boolean", "label": "OK?"}]}]}


def _published_report(org):
    customer = Customer.objects.create(organization=org, name="Jane", email="jane@x.com")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(CreateTemplateCommand(organization_id=org.id, name="T", schema=SCHEMA)).id,
        organization_id=org.id,
    )
    insp = create_inspection(CreateInspectionCommand(organization_id=org.id, property_id=prop.id, template_version_id=version.id))
    token = generate_token()
    report = Report.objects.create(
        organization=org, inspection=insp, version=1, status=ReportStatus.PUBLISHED,
        public_token_hash=hash_token(token), public_expires_at=timezone.now() + timedelta(days=30),
        published_at=timezone.now(), snapshot_data={"findings": [{"id": "f1", "title": "Leaky faucet", "severity": "low"}]},
    )
    return report, token


def test_public_repair_request_builder(api_client, make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    report, token = _published_report(org)

    # Buyer adds a finding to their repair request list from the public report.
    r = api_client.post(f"/api/v1/public/reports/{token}/repair-items/",
                        {"finding_id": "f1", "title": "Leaky faucet", "severity": "low", "action": "replace", "author_name": "Jane"},
                        format="json")
    assert r.status_code == 201
    item_id = r.json()["id"]

    # It shows on the public report...
    pub = api_client.get(f"/api/v1/public/reports/{token}/").json()
    assert len(pub["repair_items"]) == 1 and pub["repair_items"][0]["action"] == "replace"

    # ...and to the inspector.
    api_client.force_authenticate(owner)
    detail = api_client.get(f"/api/v1/organizations/{org.id}/reports/{report.id}/").json()
    assert len(detail["repair_items"]) == 1

    # Buyer can remove it.
    api_client.force_authenticate(None)
    d = api_client.delete(f"/api/v1/public/reports/{token}/repair-items/{item_id}/")
    assert d.status_code == 204
    assert api_client.get(f"/api/v1/public/reports/{token}/").json()["repair_items"] == []
