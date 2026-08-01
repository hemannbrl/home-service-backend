"""Regression tests for the audit fixes (BUG-1, 4, 6, 7)."""
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.customers.models import Customer

pytestmark = pytest.mark.django_db


def test_email_change_resets_verification(api_client, make_user, django_capture_on_commit_callbacks):
    user = make_user(email="me@x.com", email_verified=True)
    user.set_password("Right!2345")
    user.save()
    api_client.force_authenticate(user)
    with django_capture_on_commit_callbacks(execute=True):
        r = api_client.patch("/api/v1/auth/profile/", {"email": "moved@x.com", "current_password": "Right!2345"}, format="json")
    assert r.status_code == 200
    user.refresh_from_db()
    assert user.email == "moved@x.com"
    assert user.email_verified is False  # BUG-1: must re-verify the new inbox


def test_portal_contact_requires_verification(api_client, make_user, make_org):
    org = make_org(make_user(email="pro@firm.com"))
    client = make_user(email="unverified@home.com", email_verified=False)
    api_client.force_authenticate(client)
    r = api_client.post(f"/api/v1/portal/directory/{org.id}/contact/")
    assert r.status_code == 403  # BUG-7
    assert not Customer.objects.filter(email="unverified@home.com").exists()


def test_reschedule_rearms_reminder(make_user, make_org, django_capture_on_commit_callbacks):
    from apps.inspection_templates.services.manage_template import (
        CreateTemplateCommand,
        create_template,
        publish_version,
    )
    from apps.inspections.services.create_inspection import (
        CreateInspectionCommand,
        create_inspection,
    )
    from apps.inspections.services.schedule import ScheduleCommand, schedule_inspection
    from apps.properties.models import Property

    org = make_org(make_user())
    customer = Customer.objects.create(organization=org, name="Jane", email="jane@x.com")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(CreateTemplateCommand(organization_id=org.id, name="T",
            schema={"sections": [{"key": "s", "title": "S", "fields": [{"key": "ok", "type": "boolean", "label": "OK?"}]}]})).id,
        organization_id=org.id,
    )
    insp = create_inspection(CreateInspectionCommand(organization_id=org.id, property_id=prop.id, template_version_id=version.id))
    insp.reminder_sent_at = timezone.now()
    insp.save(update_fields=["reminder_sent_at"])

    with django_capture_on_commit_callbacks(execute=True):
        schedule_inspection(ScheduleCommand(
            organization_id=org.id, inspection_id=insp.id,
            scheduled_at=timezone.now() + timedelta(days=1),
        ))
    insp.refresh_from_db()
    assert insp.reminder_sent_at is None  # BUG-4: new time -> reminder re-armed
