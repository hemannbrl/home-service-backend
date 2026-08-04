import pytest

from apps.ai_assistance.models import AIRequestKind
from apps.ai_assistance.services.quote_ai import homeowner_narrative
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


def test_homeowner_narrative(make_org, make_user):
    org = make_org(make_user())
    inspection = _inspection(org)
    draft = homeowner_narrative(organization_id=org.id, inspection_id=inspection.id)
    assert draft.kind == AIRequestKind.HOMEOWNER_NARRATIVE
    assert draft.output_json["narrative"]
