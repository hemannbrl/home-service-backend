"""Client portal: a registered client sees their reports/quotes/inspections across
orgs by email, can chat, and can connect with an inspector from the directory.
"""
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
from apps.quotes.models import Quote, QuoteStatus
from apps.reports.models import ReportComment
from tests.integration._helpers import review_ready_report

pytestmark = pytest.mark.django_db

SCHEMA = {"sections": [{"key": "s", "title": "S", "fields": [
    {"key": "ok", "type": "boolean", "label": "OK?", "required": True}
]}]}


def _published_report(org, email, api_client, owner, capture):
    customer = Customer.objects.create(organization=org, name="Client", email=email)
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
    with capture(execute=True):
        review_ready_report(org, inspection)
        api_client.post(f"/api/v1/organizations/{org.id}/inspections/{inspection.id}/send/")
    api_client.force_authenticate(None)
    return customer, inspection


def test_client_portal_cross_org(api_client, make_user, make_org, django_capture_on_commit_callbacks):
    # Two independent inspectors, both with a customer sharing the client's email.
    email = "client@home.com"
    owner_a = make_user(email="a@firm.com")
    org_a = make_org(owner_a)
    owner_b = make_user(email="b@firm.com")
    org_b = make_org(owner_b)
    _published_report(org_a, email, api_client, owner_a, django_capture_on_commit_callbacks)
    _published_report(org_b, email, api_client, owner_b, django_capture_on_commit_callbacks)

    # The homeowner registers a portal account with that email.
    client = make_user(email=email, full_name="Home Owner")
    api_client.force_authenticate(client)

    summary = api_client.get("/api/v1/portal/summary/").json()
    assert summary["counts"]["reports"] == 2          # sees both inspectors' reports
    assert len(summary["organizations"]) == 2

    reports = api_client.get("/api/v1/portal/reports/").json()
    assert len(reports) == 2
    report_id = reports[0]["id"]

    detail = api_client.get(f"/api/v1/portal/reports/{report_id}/").json()
    assert "snapshot_data" in detail and detail["pdf_url"]

    # Opening the report auto-confirms receipt (no button to click).
    from apps.reports.models import Report
    assert Report.objects.get(id=report_id).access_logs.filter(action="confirm_receipt").exists()

    # Client posts a message from the portal (authenticated, no token).
    msg = api_client.post(f"/api/v1/portal/reports/{report_id}/messages/", {"body": "Question?"}, format="json")
    assert msg.status_code == 201
    assert ReportComment.objects.filter(body="Question?", author_role="client").exists()

    # Directory: both orgs listed and connected.
    directory = api_client.get("/api/v1/portal/directory/").json()
    assert all(o["connected"] for o in directory)


def test_client_cannot_see_others_reports(api_client, make_user, make_org, django_capture_on_commit_callbacks):
    owner = make_user(email="owner@firm.com")
    org = make_org(owner)
    _published_report(org, "someoneelse@home.com", api_client, owner, django_capture_on_commit_callbacks)

    stranger = make_user(email="stranger@home.com")
    api_client.force_authenticate(stranger)
    assert api_client.get("/api/v1/portal/reports/").json() == []
    assert api_client.get("/api/v1/portal/summary/").json()["counts"]["reports"] == 0


def test_portal_quote_respond(api_client, make_user, make_org):
    email = "buyer@home.com"
    owner = make_user(email="o@firm.com")
    org = make_org(owner)
    customer = Customer.objects.create(organization=org, name="Buyer", email=email)
    quote = Quote.objects.create(organization=org, customer=customer, status=QuoteStatus.SENT)

    client = make_user(email=email)
    api_client.force_authenticate(client)
    resp = api_client.post(f"/api/v1/portal/quotes/{quote.id}/respond/", {"approve": True}, format="json")
    assert resp.status_code == 200
    quote.refresh_from_db()
    assert quote.status == QuoteStatus.APPROVED


def test_portal_connect_creates_customer(api_client, make_user, make_org):
    owner = make_user(email="o2@firm.com")
    org = make_org(owner)
    client = make_user(email="new@home.com", full_name="New Client")
    api_client.force_authenticate(client)
    resp = api_client.post(f"/api/v1/portal/directory/{org.id}/contact/")
    assert resp.status_code == 201
    assert Customer.objects.filter(organization=org, email="new@home.com").exists()
