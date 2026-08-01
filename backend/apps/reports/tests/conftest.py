import pytest

from apps.customers.models import Customer
from apps.findings.models import Finding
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

SCHEMA = {"sections": [{"key": "s", "title": "S", "fields": [
    {"key": "ok", "type": "boolean", "label": "OK?"}
]}]}


@pytest.fixture
def approved_inspection(make_user, make_org):
    """Return (owner, org, inspection) with the inspection in APPROVED state."""
    owner = make_user()
    org = make_org(owner)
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
    Finding.objects.create(
        organization=org, inspection=inspection, title="Missing shingles", severity="high",
        recommended_action="Repair within 30 days",
    )
    inspection.status = InspectionStatus.APPROVED
    inspection.save(update_fields=["status"])
    return owner, org, inspection
