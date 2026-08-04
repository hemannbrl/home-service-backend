import pytest

from apps.ai_assistance.actions import get_action
from apps.ai_assistance.context import build_inspection_context
from apps.ai_assistance.models import AIRequest, AIRequestKind, OrgAISettings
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
from shared.exceptions import ConflictError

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


def _run_summary(org, inspection):
    ctx = build_inspection_context(organization_id=org.id, inspection_id=inspection.id)
    return get_action(AIRequestKind.EXECUTIVE_SUMMARY).run(context=ctx)


def test_no_settings_allows_ai(make_user, make_org):
    org = make_org(make_user())
    inspection = _inspection(org)
    assert _run_summary(org, inspection).output_json["summary"]  # default: enabled/unlimited


def test_disabled_org_blocks_ai(make_user, make_org):
    org = make_org(make_user())
    OrgAISettings.objects.create(organization=org, enabled=False)
    inspection = _inspection(org)
    with pytest.raises(ConflictError):
        _run_summary(org, inspection)


def test_usage_stats(make_user, make_org):
    from apps.ai_assistance.budget import ai_usage_stats

    org = make_org(make_user())
    inspection = _inspection(org)
    _run_summary(org, inspection)  # one AI request
    stats = ai_usage_stats(org.id)
    assert stats["total"] >= 1
    assert "accept_rate" in stats and "edit_rate" in stats
    assert any(k["kind"] == AIRequestKind.EXECUTIVE_SUMMARY for k in stats["by_kind"])


def test_exhausted_budget_blocks_ai(make_user, make_org):
    org = make_org(make_user())
    OrgAISettings.objects.create(organization=org, monthly_budget_cents=1)
    inspection = _inspection(org)
    # Prior spend this month already meets the 1-cent cap.
    AIRequest.objects.create(
        organization=org, kind=AIRequestKind.EXECUTIVE_SUMMARY,
        model_name="x", prompt_version="v", input_hash="h", cost_cents=5,
    )
    with pytest.raises(ConflictError):
        _run_summary(org, inspection)
