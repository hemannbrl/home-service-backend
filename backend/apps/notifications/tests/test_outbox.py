import pytest

from apps.notifications.models import Notification, OutboxEvent, OutboxStatus
from apps.notifications.tasks import process_outbox_event

pytestmark = pytest.mark.django_db


def test_unknown_event_is_noop(make_user, make_org):
    org = make_org(make_user())
    event = OutboxEvent.objects.create(
        event_type="something.unknown", payload={}, organization=org
    )
    process_outbox_event(str(event.id))
    event.refresh_from_db()
    assert event.status == OutboxStatus.PROCESSED


def test_report_published_emails_customer_and_scrubs_token(make_user, make_org, mailoutbox):
    org = make_org(make_user())
    event = OutboxEvent.objects.create(
        event_type="report.published",
        organization=org,
        payload={
            "report_id": "r1",
            "recipient_email": "customer@example.com",
            "public_url": "http://localhost:3000/reports/public/secret-token/",
        },
    )
    process_outbox_event(str(event.id))

    assert len(mailoutbox) == 1
    assert "secret-token" in mailoutbox[0].body
    event.refresh_from_db()
    assert event.status == OutboxStatus.PROCESSED
    # The public token must not linger in the outbox row after delivery.
    assert event.payload == {"delivered": True}
    assert Notification.objects.filter(recipient_email="customer@example.com").exists()


def test_submitted_notifies_reviewers(make_user, make_org, mailoutbox):
    from apps.customers.models import Customer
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
    from apps.properties.models import Property

    owner = make_user(email="owner@example.com")  # owner has inspection.review
    org = make_org(owner)
    customer = Customer.objects.create(organization=org, name="Jane")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(
            CreateTemplateCommand(
                organization_id=org.id, name="T",
                schema={"sections": [{"key": "s", "title": "S", "fields": [
                    {"key": "ok", "type": "boolean", "label": "OK?"}]}]},
            )
        ).id,
        organization_id=org.id,
    )
    inspection = create_inspection(
        CreateInspectionCommand(
            organization_id=org.id, property_id=prop.id, template_version_id=version.id
        )
    )
    inspection.status = InspectionStatus.IN_PROGRESS
    inspection.save(update_fields=["status"])

    event = OutboxEvent.objects.create(
        event_type="inspection.submitted",
        organization=org,
        payload={"inspection_id": str(inspection.id)},
    )
    process_outbox_event(str(event.id))

    assert any(m.to == ["owner@example.com"] for m in mailoutbox)
