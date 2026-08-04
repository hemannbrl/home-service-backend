"""GROW-3: analytics summary."""
import pytest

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
from apps.inspections.services.save_response import SaveResponseCommand, save_response
from apps.properties.models import Property
from tests.integration._helpers import review_ready_report

pytestmark = pytest.mark.django_db

SCHEMA = {"sections": [{"key": "s", "title": "S", "fields": [{"key": "ok", "type": "boolean", "label": "OK?", "required": True}]}]}


def test_analytics_summary(api_client, make_user, make_org, django_capture_on_commit_callbacks):
    owner = make_user()
    org = make_org(owner)
    customer = Customer.objects.create(organization=org, name="Jane", email="jane@x.com")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(CreateTemplateCommand(organization_id=org.id, name="T", schema=SCHEMA)).id,
        organization_id=org.id,
    )
    insp = create_inspection(CreateInspectionCommand(organization_id=org.id, property_id=prop.id, template_version_id=version.id))
    save_response(SaveResponseCommand(inspection_id=insp.id, organization_id=org.id, field_key="ok", value=True))
    api_client.force_authenticate(owner)
    with django_capture_on_commit_callbacks(execute=True):
        review_ready_report(org, insp)
        api_client.post(f"/api/v1/organizations/{org.id}/inspections/{insp.id}/send/")

    a = api_client.get(f"/api/v1/organizations/{org.id}/analytics/").json()
    assert a["inspections"]["total"] == 1
    assert a["reports_published"] == 1
    assert "approval_rate" in a["quotes"]
    assert a["funnel"]["inspections"] == 1
