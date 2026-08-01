"""SCHED-3: appointment reminder sweep."""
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
from apps.inspections.services.reminders import send_due_reminders
from apps.properties.models import Property

pytestmark = pytest.mark.django_db

SCHEMA = {"sections": [{"key": "s", "title": "S", "fields": [{"key": "ok", "type": "boolean", "label": "OK?"}]}]}


def _inspection(org, when):
    customer = Customer.objects.create(organization=org, name="Jane", email="jane@x.com")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(CreateTemplateCommand(organization_id=org.id, name="T", schema=SCHEMA)).id,
        organization_id=org.id,
    )
    insp = create_inspection(CreateInspectionCommand(organization_id=org.id, property_id=prop.id, template_version_id=version.id))
    insp.scheduled_at = when
    insp.save(update_fields=["scheduled_at"])
    return insp


def test_reminders_only_for_upcoming_and_once(make_user, make_org, django_capture_on_commit_callbacks, mailoutbox):
    org = make_org(make_user())
    soon = _inspection(org, timezone.now() + timedelta(hours=6))
    _inspection(org, timezone.now() + timedelta(days=5))  # outside window

    with django_capture_on_commit_callbacks(execute=True):
        n = send_due_reminders(within_hours=24)
    assert n == 1
    assert any("reminder" in m.subject.lower() for m in mailoutbox)

    soon.refresh_from_db()
    assert soon.reminder_sent_at is not None

    # Idempotent: a second sweep sends nothing.
    with django_capture_on_commit_callbacks(execute=True):
        assert send_due_reminders(within_hours=24) == 0
