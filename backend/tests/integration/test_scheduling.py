"""Inspection scheduling + calendar filtering."""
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

pytestmark = pytest.mark.django_db

SCHEMA = {"sections": [{"key": "s", "title": "S", "fields": [
    {"key": "ok", "type": "boolean", "label": "OK?", "required": True}
]}]}


def _make_inspection(org):
    customer = Customer.objects.create(organization=org, name="Jane", email="jane@x.com")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(CreateTemplateCommand(organization_id=org.id, name="T", schema=SCHEMA)).id,
        organization_id=org.id,
    )
    return create_inspection(CreateInspectionCommand(
        organization_id=org.id, property_id=prop.id, template_version_id=version.id,
    ))


def test_schedule_notifies_customer_and_appears_in_calendar(
    api_client, make_user, make_org, django_capture_on_commit_callbacks, mailoutbox
):
    owner = make_user()
    org = make_org(owner)
    inspection = _make_inspection(org)
    api_client.force_authenticate(owner)

    when = (timezone.now() + timedelta(days=2)).replace(microsecond=0)
    with django_capture_on_commit_callbacks(execute=True):
        r = api_client.post(
            f"/api/v1/organizations/{org.id}/inspections/{inspection.id}/schedule/",
            {"scheduled_at": when.isoformat(), "duration_minutes": 90},
            format="json",
        )
    assert r.status_code == 200
    assert r.json()["duration_minutes"] == 90
    assert any(m.to == ["jane@x.com"] and "scheduled" in m.subject.lower() for m in mailoutbox)

    # Calendar window includes it; a window after it does not.
    frm = (timezone.now() + timedelta(days=1)).isoformat()
    to = (timezone.now() + timedelta(days=3)).isoformat()
    base = f"/api/v1/organizations/{org.id}/inspections/"
    cal = api_client.get(base, {"scheduled_from": frm, "scheduled_to": to})
    assert any(i["id"] == str(inspection.id) for i in cal.json()["results"])

    empty = api_client.get(base, {"scheduled_from": to})
    assert all(i["id"] != str(inspection.id) for i in empty.json()["results"])
