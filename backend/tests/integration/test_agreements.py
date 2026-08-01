"""PAY-3: e-sign inspection agreements."""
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


def test_agreement_send_and_sign(api_client, make_user, make_org, django_capture_on_commit_callbacks, mailoutbox):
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
        r = api_client.post(f"/api/v1/organizations/{org.id}/inspections/{insp.id}/agreement/", {}, format="json")
    assert r.status_code == 201
    body = next(m.body for m in mailoutbox if m.to == ["jane@x.com"])
    token = re.search(r"/agreements/([^/\s]+)", body).group(1)

    # Customer views + signs.
    view = api_client.get(f"/api/v1/public/agreements/{token}/").json()
    assert view["signed"] is False and "AGREEMENT" in view["body"]
    signed = api_client.post(f"/api/v1/public/agreements/{token}/", {"name": "Jane Homeowner"}, format="json")
    assert signed.status_code == 201

    # Inspector sees signed status.
    api_client.force_authenticate(owner)
    status = api_client.get(f"/api/v1/organizations/{org.id}/inspections/{insp.id}/agreement/").json()
    assert status["signed"] is True and status["signer_name"] == "Jane Homeowner"
