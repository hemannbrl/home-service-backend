"""Email verification + portal data gating."""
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
from apps.inspections.services.save_response import SaveResponseCommand, save_response
from apps.properties.models import Property
from tests.integration._helpers import review_ready_report

pytestmark = pytest.mark.django_db

SCHEMA = {"sections": [{"key": "s", "title": "S", "fields": [
    {"key": "ok", "type": "boolean", "label": "OK?", "required": True}
]}]}


def test_register_sends_verification_and_verify_flow(api_client, mailoutbox, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        r = api_client.post("/api/v1/auth/register/", {"email": "v@x.com", "password": "Strong!pass9"}, format="json")
    assert r.status_code == 201
    assert r.json()["email_verified"] is False
    assert any(m.to == ["v@x.com"] for m in mailoutbox)

    body = next(m.body for m in mailoutbox if m.to == ["v@x.com"])
    token = re.search(r"token=([^&\s]+)", body).group(1)
    ok = api_client.post("/api/v1/auth/verify-email/", {"token": token}, format="json")
    assert ok.status_code == 200
    assert api_client.get("/api/v1/auth/me/").json()["email_verified"] is True


def test_portal_hidden_until_verified(api_client, make_user, make_org, django_capture_on_commit_callbacks):
    email = "owner@home.com"
    inspector = make_user(email="pro@firm.com")
    org = make_org(inspector)
    customer = Customer.objects.create(organization=org, name="Owner", email=email)
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(CreateTemplateCommand(organization_id=org.id, name="T", schema=SCHEMA)).id,
        organization_id=org.id,
    )
    inspection = create_inspection(CreateInspectionCommand(organization_id=org.id, property_id=prop.id, template_version_id=version.id))
    save_response(SaveResponseCommand(inspection_id=inspection.id, organization_id=org.id, field_key="ok", value=True))
    api_client.force_authenticate(inspector)
    with django_capture_on_commit_callbacks(execute=True):
        review_ready_report(org, inspection)
        api_client.post(f"/api/v1/organizations/{org.id}/inspections/{inspection.id}/send/")

    client = make_user(email=email, email_verified=False)  # unverified
    api_client.force_authenticate(client)
    assert api_client.get("/api/v1/portal/reports/").json() == []  # gated

    client.email_verified = True
    client.save()
    assert len(api_client.get("/api/v1/portal/reports/").json()) == 1  # now visible


def test_magic_link_auto_verifies(api_client, make_user, mailoutbox, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        api_client.post("/api/v1/auth/magic-link/", {"email": "ml@x.com"}, format="json")
    token = re.search(r"token=([^&\s]+)", next(m.body for m in mailoutbox if m.to == ["ml@x.com"])).group(1)
    r = api_client.post("/api/v1/auth/magic-link/verify/", {"token": token}, format="json")
    assert r.json()["email_verified"] is True
