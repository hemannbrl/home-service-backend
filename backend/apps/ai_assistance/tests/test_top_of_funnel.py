import pytest

from apps.ai_assistance.models import AIRequest, AIRequestKind
from apps.ai_assistance.services.top_of_funnel import (
    create_template_from_ai_request,
    draft_marketing,
    parse_intake,
)
from apps.ai_assistance.validation import validate_template
from apps.inspection_templates.models import TemplateVersion
from shared.exceptions import ValidationError

pytestmark = pytest.mark.django_db


def test_parse_intake_returns_fields(make_org, make_user):
    org = make_org(make_user())
    draft = parse_intake(organization_id=org.id, text="Hi, this is Jane at 5 Oak St, call 555-1234")
    assert draft.kind == AIRequestKind.INTAKE_PARSE
    # all expected fields present (strings, possibly empty)
    for key in ("name", "email", "phone", "address", "preferred_time", "notes"):
        assert key in draft.output_json


def test_intake_empty_rejected(make_org, make_user):
    org = make_org(make_user())
    with pytest.raises(ValidationError):
        parse_intake(organization_id=org.id, text="  ")


def test_marketing_draft(make_org, make_user):
    org = make_org(make_user())
    draft = draft_marketing(organization_id=org.id, goal="win back lapsed customers")
    assert draft.kind == AIRequestKind.MARKETING_DRAFT
    assert draft.output_json["subject"] and draft.output_json["body"]


def test_validate_template_slugs_keys_and_clamps_types():
    cleaned = validate_template({
        "name": "Roof Inspection",
        "sections": [
            {"title": "Exterior", "fields": [
                {"label": "Shingle condition", "type": "select"},
                {"label": "Shingle condition", "type": "weird"},   # dup label + bad type
            ]},
            {"title": "", "fields": []},                            # dropped (no title)
        ],
    })
    assert cleaned["name"] == "Roof Inspection"
    assert len(cleaned["sections"]) == 1
    keys = [f["key"] for f in cleaned["sections"][0]["fields"]]
    assert keys == ["shingle-condition", "shingle-condition-2"]      # unique keys
    assert cleaned["sections"][0]["fields"][1]["type"] == "text"     # bad type clamped


def test_confirm_template_creates_draft_version(make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    draft = AIRequest.objects.create(
        organization=org, kind=AIRequestKind.TEMPLATE_GENERATE,
        model_name="fake", prompt_version="v1", input_hash="h",
        output_json={
            "name": "HVAC Inspection",
            "sections": [{"key": "cooling", "title": "Cooling", "fields": [
                {"key": "filter_ok", "label": "Filter OK?", "type": "boolean"}
            ]}],
        },
    )
    version = create_template_from_ai_request(
        request_id=draft.id, organization_id=org.id, accepted_by_id=owner.id
    )
    assert isinstance(version, TemplateVersion)
    draft.refresh_from_db()
    assert draft.accepted is True
