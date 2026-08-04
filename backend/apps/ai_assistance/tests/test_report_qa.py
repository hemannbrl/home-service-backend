import pytest

from apps.ai_assistance.models import AIRequestKind
from apps.ai_assistance.services.report_qa import ask_report_question
from apps.customers.models import Customer
from apps.findings.services.manage_finding import CreateFindingCommand, create_finding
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
from apps.reports.models import Report, ReportStatus
from apps.reports.tokens import hash_token
from shared.exceptions import ValidationError

pytestmark = pytest.mark.django_db

SCHEMA = {"sections": [{"key": "s", "title": "S", "fields": [
    {"key": "ok", "type": "boolean", "label": "OK?"}
]}]}


def _published_report(org, token):
    customer = Customer.objects.create(organization=org, name="Jane")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(
            CreateTemplateCommand(organization_id=org.id, name="T", schema=SCHEMA)
        ).id,
        organization_id=org.id,
    )
    inspection = create_inspection(
        CreateInspectionCommand(
            organization_id=org.id, property_id=prop.id, template_version_id=version.id
        )
    )
    create_finding(
        CreateFindingCommand(
            organization_id=org.id, inspection_id=inspection.id,
            title="Cracked shingles on south slope", severity="medium",
        )
    )
    return Report.objects.create(
        organization=org, inspection=inspection, version=1,
        status=ReportStatus.PUBLISHED, public_token_hash=hash_token(token),
    )


def test_ask_answers_grounded_and_audited(make_org, make_user):
    org = make_org(make_user())
    token = "z" * 43
    _published_report(org, token)

    ai = ask_report_question(token=token, question="Is my roof okay?")
    assert ai.kind == AIRequestKind.REPORT_QA
    assert ai.output_json["answer"]
    assert ai.organization_id == org.id       # org-scoped audit even for a public question
    assert ai.accepted is False               # read-only, no accept step


def test_empty_question_rejected():
    with pytest.raises(ValidationError):
        ask_report_question(token="whatever", question="   ")
