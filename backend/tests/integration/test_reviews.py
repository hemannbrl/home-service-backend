"""GROW-1: review request + submission."""
import re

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
from apps.properties.models import Property

pytestmark = pytest.mark.django_db

SCHEMA = {"sections": [{"key": "s", "title": "S", "fields": [{"key": "ok", "type": "boolean", "label": "OK?"}]}]}


def test_request_and_submit_review(api_client, make_user, make_org, django_capture_on_commit_callbacks, mailoutbox):
    owner = make_user()
    org = make_org(owner)
    customer = Customer.objects.create(organization=org, name="Jane", email="jane@x.com")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(CreateTemplateCommand(organization_id=org.id, name="T", schema=SCHEMA)).id,
        organization_id=org.id,
    )
    insp = create_inspection(CreateInspectionCommand(organization_id=org.id, property_id=prop.id, template_version_id=version.id))
    api_client.force_authenticate(owner)

    with django_capture_on_commit_callbacks(execute=True):
        r = api_client.post(f"/api/v1/organizations/{org.id}/inspections/{insp.id}/review-request/", {}, format="json")
    assert r.status_code == 201
    token = re.search(r"/review/([^/\s]+)", next(m.body for m in mailoutbox if m.to == ["jane@x.com"])).group(1)

    api_client.force_authenticate(None)
    assert api_client.get(f"/api/v1/public/reviews/{token}/").json()["submitted"] is False
    s = api_client.post(f"/api/v1/public/reviews/{token}/", {"rating": 5, "body": "Great!", "author_name": "Jane"}, format="json")
    assert s.status_code == 201

    api_client.force_authenticate(owner)
    data = api_client.get(f"/api/v1/organizations/{org.id}/reviews/").json()
    assert data["summary"]["average"] == 5.0 and data["summary"]["count"] == 1
    assert data["reviews"][0]["body"] == "Great!"
