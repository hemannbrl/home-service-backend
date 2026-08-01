"""GROW-2: recurring service plans auto-schedule visits."""
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.customers.models import Customer
from apps.inspection_templates.services.manage_template import (
    CreateTemplateCommand,
    create_template,
    publish_version,
)
from apps.inspections.models import Inspection
from apps.properties.models import Property
from apps.service_plans.models import ServicePlan
from apps.service_plans.services import process_due_plans

pytestmark = pytest.mark.django_db

SCHEMA = {"sections": [{"key": "s", "title": "S", "fields": [{"key": "ok", "type": "boolean", "label": "OK?"}]}]}


def test_due_plan_creates_inspection_and_advances(make_user, make_org, django_capture_on_commit_callbacks):
    org = make_org(make_user())
    customer = Customer.objects.create(organization=org, name="Jane", email="jane@x.com")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(CreateTemplateCommand(organization_id=org.id, name="T", schema=SCHEMA)).id,
        organization_id=org.id,
    )
    due_at = timezone.now() - timedelta(minutes=1)
    plan = ServicePlan.objects.create(
        organization=org, customer=customer, property=prop, template_version=version,
        cadence=ServicePlan.QUARTERLY, next_visit_at=due_at, active=True,
    )
    before = Inspection.objects.filter(organization=org).count()
    with django_capture_on_commit_callbacks(execute=True):
        n = process_due_plans()
    assert n == 1
    assert Inspection.objects.filter(organization=org).count() == before + 1

    plan.refresh_from_db()
    assert plan.next_visit_at > due_at  # advanced by cadence

    # Not due again immediately.
    assert process_due_plans() == 0
