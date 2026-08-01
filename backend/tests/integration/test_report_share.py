"""INSP-2: agent sharing (own token, homeowner link unaffected)."""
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


def test_agent_share_has_own_working_token(api_client, make_user, make_org, django_capture_on_commit_callbacks, mailoutbox):
    import re

    owner = make_user()
    org = make_org(owner)
    customer = Customer.objects.create(organization=org, name="Jane", email="jane@x.com")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(CreateTemplateCommand(organization_id=org.id, name="T", schema=SCHEMA)).id,
        organization_id=org.id,
    )
    insp = create_inspection(CreateInspectionCommand(organization_id=org.id, property_id=prop.id, template_version_id=version.id))
    home_token = generate_token()
    report = Report.objects.create(
        organization=org, inspection=insp, version=1, status=ReportStatus.PUBLISHED,
        public_token_hash=hash_token(home_token), public_expires_at=timezone.now() + timedelta(days=30),
        published_at=timezone.now(), snapshot_data={"findings": []},
    )

    api_client.force_authenticate(owner)
    with django_capture_on_commit_callbacks(execute=True):
        r = api_client.post(f"/api/v1/organizations/{org.id}/reports/{report.id}/share/",
                            {"name": "Agent Amy", "email": "amy@realty.com"}, format="json")
    assert r.status_code == 201
    agent_token = re.search(r"/reports/public/([^/\s]+)", next(m.body for m in mailoutbox if m.to == ["amy@realty.com"])).group(1)

    # Agent's token resolves to the same report...
    api_client.force_authenticate(None)
    assert api_client.get(f"/api/v1/public/reports/{agent_token}/").status_code == 200
    # ...and the homeowner's original token still works (not rotated).
    assert api_client.get(f"/api/v1/public/reports/{home_token}/").status_code == 200
