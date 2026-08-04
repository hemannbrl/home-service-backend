"""FLOW end-to-end: intake -> profile, and one-click send -> report + quote."""
from urllib.parse import urlparse

import pytest

from apps.customers.models import Customer, IntakeRequest
from apps.customers.services.intake import (
    CreateIntakeCommand,
    SubmitIntakeCommand,
    create_intake_request,
    submit_intake,
)
from apps.findings.models import Finding
from apps.inspection_templates.services.manage_template import (
    CreateTemplateCommand,
    create_template,
    publish_version,
)
from apps.inspections.enums import InspectionStatus
from apps.inspections.services.create_inspection import (
    CreateInspectionCommand,
    create_inspection,
)
from apps.inspections.services.save_response import SaveResponseCommand, save_response
from apps.notifications.models import OutboxEvent
from apps.properties.models import Property
from apps.quotes.models import Quote
from apps.reports.models import Report, ReportStatus
from tests.integration._helpers import review_ready_report

pytestmark = pytest.mark.django_db

SCHEMA = {"sections": [{"key": "s", "title": "S", "fields": [
    {"key": "ok", "type": "boolean", "label": "OK?", "required": True}
]}]}


def test_intake_creates_customer_and_property(make_user, make_org):
    org = make_org(make_user())
    create_intake_request(CreateIntakeCommand(organization_id=org.id, recipient_email="home@x.com"))

    # Grab the token from the (unsent-in-test) outbox event.
    event = OutboxEvent.objects.get(event_type="intake.requested")
    token = urlparse(event.payload["link"]).path.rstrip("/").rsplit("/", 1)[-1]

    submit_intake(SubmitIntakeCommand(
        token=token, name="Jane Homeowner", phone="555", address_line1="1 Main St", city="Springfield",
    ))
    intake = IntakeRequest.objects.get()
    assert intake.status == "completed"
    assert Customer.objects.filter(organization=org, name="Jane Homeowner").exists()
    assert Property.objects.filter(organization=org, address_line1="1 Main St").exists()


def test_one_click_send_publishes_report(
    api_client, make_user, make_org, django_capture_on_commit_callbacks, mailoutbox
):
    owner = make_user()
    org = make_org(owner)
    customer = Customer.objects.create(organization=org, name="Jane", email="jane@x.com")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(CreateTemplateCommand(organization_id=org.id, name="T", schema=SCHEMA)).id,
        organization_id=org.id,
    )
    inspection = create_inspection(CreateInspectionCommand(
        organization_id=org.id, property_id=prop.id, template_version_id=version.id,
    ))
    save_response(SaveResponseCommand(
        inspection_id=inspection.id, organization_id=org.id, field_key="ok", value=True,
    ))
    Finding.objects.create(organization=org, inspection=inspection, title="Fix flashing", recommended_action="Reseal", severity="high")

    api_client.force_authenticate(owner)
    with django_capture_on_commit_callbacks(execute=True):
        review_ready_report(org, inspection)
        resp = api_client.post(f"/api/v1/organizations/{org.id}/inspections/{inspection.id}/send/")
    assert resp.status_code == 200

    inspection.refresh_from_db()
    assert inspection.status == InspectionStatus.PUBLISHED

    report = Report.objects.get(inspection=inspection)
    assert report.status == ReportStatus.PUBLISHED  # auto-published
    assert report.public_token_hash                 # homeowner has a link

    # Sending the report no longer creates a quote — the quote is a separate
    # deliverable the inspector builds and sends from the inspection's Quote section.
    assert not Quote.objects.filter(inspection=inspection).exists()

    # Homeowner received the report email.
    assert any(m.to == ["jane@x.com"] for m in mailoutbox)

    # ...and that email is visible in the Activity log with its clickable link.
    activity = api_client.get(f"/api/v1/organizations/{org.id}/notifications/")
    assert activity.status_code == 200
    messages = activity.json()["results"]
    report_msg = next(m for m in messages if m["recipient_email"] == "jane@x.com")
    assert report_msg["status"] == "sent"
    assert "http" in report_msg["body"]  # the public report link the homeowner clicks
    assert "/portal" in report_msg["body"]  # every homeowner email invites them to the portal


def test_report_two_way_messaging(
    api_client, make_user, make_org, django_capture_on_commit_callbacks, mailoutbox
):
    owner = make_user()
    org = make_org(owner)
    customer = Customer.objects.create(organization=org, name="Jane", email="jane@x.com")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(CreateTemplateCommand(organization_id=org.id, name="T", schema=SCHEMA)).id,
        organization_id=org.id,
    )
    inspection = create_inspection(CreateInspectionCommand(
        organization_id=org.id, property_id=prop.id, template_version_id=version.id,
    ))
    save_response(SaveResponseCommand(
        inspection_id=inspection.id, organization_id=org.id, field_key="ok", value=True,
    ))
    api_client.force_authenticate(owner)
    with django_capture_on_commit_callbacks(execute=True):
        review_ready_report(org, inspection)
        api_client.post(f"/api/v1/organizations/{org.id}/inspections/{inspection.id}/send/")

    report = Report.objects.get(inspection=inspection)
    token_hash = report.public_token_hash
    base = f"/api/v1/organizations/{org.id}/inspections/{inspection.id}/messages"

    # Inspector replies -> emails the client (pointing at the portal).
    with django_capture_on_commit_callbacks(execute=True):
        r = api_client.post(f"{base}/", {"body": "Thanks, I'll take a look."}, format="json")
    assert r.status_code == 201
    assert r.json()["author_role"] == "inspector"
    assert any(m.to == ["jane@x.com"] and "reply" in m.subject.lower() for m in mailoutbox)

    report.refresh_from_db()
    # BUG-3: the report's public token must NOT rotate — prior links stay valid.
    assert report.public_token_hash == token_hash

    # Thread is visible to the inspector.
    thread = api_client.get(f"{base}/").json()
    assert thread["messages"][-1]["body"] == "Thanks, I'll take a look."
