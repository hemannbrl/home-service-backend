import pytest

from apps.ai_assistance.models import AIRequestKind
from apps.ai_assistance.services.generate_summary import (
    GenerateSummaryCommand,
    accept_ai_request,
    generate_summary,
)
from apps.ai_assistance.validation import validate_executive_summary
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
from shared.exceptions import ValidationError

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


def test_generate_creates_audited_draft(make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    inspection = _inspection(org)

    ai_request = generate_summary(
        GenerateSummaryCommand(
            organization_id=org.id, inspection_id=inspection.id, requested_by_id=owner.id
        )
    )
    assert ai_request.kind == AIRequestKind.EXECUTIVE_SUMMARY
    assert ai_request.output_json["summary"]
    assert ai_request.input_hash
    assert ai_request.model_name
    assert ai_request.accepted is False


def test_accept_records_reviewer(make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    inspection = _inspection(org)
    ai_request = generate_summary(
        GenerateSummaryCommand(organization_id=org.id, inspection_id=inspection.id)
    )
    accepted = accept_ai_request(
        request_id=ai_request.id, organization_id=org.id, accepted_by_id=owner.id
    )
    assert accepted.accepted is True
    assert accepted.accepted_by_id == owner.id


def test_validation_drops_invented_findings():
    data = {
        "summary": "Roof shows moderate wear.",
        "priority_findings": [
            {"finding_id": "real-1", "customer_explanation": "x", "recommended_action": "y"},
            {"finding_id": "invented", "customer_explanation": "z"},
        ],
    }
    cleaned = validate_executive_summary(data, valid_finding_ids={"real-1"})
    ids = [p["finding_id"] for p in cleaned["priority_findings"]]
    assert ids == ["real-1"]


def test_validation_rejects_empty_summary():
    with pytest.raises(ValidationError):
        validate_executive_summary({"summary": "  "}, valid_finding_ids=set())
