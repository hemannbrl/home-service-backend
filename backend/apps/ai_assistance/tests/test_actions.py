import pytest

from apps.ai_assistance.actions import all_actions, get_action
from apps.ai_assistance.actions.base import AIAction, ModelTier, TrustPolicy
from apps.ai_assistance.context import build_inspection_context
from apps.ai_assistance.models import AIRequestKind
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
    {"key": "ok", "type": "boolean", "label": "OK?"}
]}]}


def _inspection(org):
    customer = Customer.objects.create(organization=org, name="Jane")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(
            CreateTemplateCommand(organization_id=org.id, name="T", schema=SCHEMA)
        ).id,
        organization_id=org.id,
    )
    return create_inspection(
        CreateInspectionCommand(
            organization_id=org.id, property_id=prop.id, template_version_id=version.id
        )
    )


def test_registry_exposes_executive_summary():
    action = get_action(AIRequestKind.EXECUTIVE_SUMMARY)
    assert isinstance(action, AIAction)
    assert action.trust == TrustPolicy.APPROVE
    assert action.tier == ModelTier.STRONG
    assert action in all_actions()


def test_unknown_kind_raises():
    with pytest.raises(KeyError):
        get_action("no_such_kind")


def test_run_records_audit_fields(make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    inspection = _inspection(org)
    context = build_inspection_context(organization_id=org.id, inspection_id=inspection.id)

    ai_request = get_action(AIRequestKind.EXECUTIVE_SUMMARY).run(
        context=context, requested_by_id=owner.id
    )
    # tier routed to the fake provider's model, latency + cost captured, org scoped.
    assert ai_request.model_name == "fake-strong"
    assert ai_request.latency_ms >= 0
    assert ai_request.organization_id == org.id
    assert ai_request.inspection_id == inspection.id
    assert ai_request.input_hash
