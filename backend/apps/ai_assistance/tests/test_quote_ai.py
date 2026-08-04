from decimal import Decimal

import pytest

from apps.ai_assistance.models import AIRequest, AIRequestKind
from apps.ai_assistance.services.quote_ai import (
    create_quote_from_ai_request,
    homeowner_narrative,
    suggest_quote_from_findings,
)
from apps.ai_assistance.validation import validate_quote_suggestion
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
from apps.quotes.models import CatalogItem, Quote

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


def test_suggest_returns_draft(make_org, make_user):
    org = make_org(make_user())
    inspection = _inspection(org)
    draft = suggest_quote_from_findings(organization_id=org.id, inspection_id=inspection.id)
    assert draft.kind == AIRequestKind.QUOTE_SUGGEST
    assert "line_items" in draft.output_json


def test_validation_drops_invented_lines():
    data = {"line_items": [
        {"finding_id": "f1", "catalog_sku": "SKU1", "quantity": 2},
        {"finding_id": "invented", "catalog_sku": "SKU1"},   # bad finding
        {"finding_id": "f1", "catalog_sku": "nope"},          # bad sku
    ]}
    cleaned = validate_quote_suggestion(
        data, valid_finding_ids={"f1"}, valid_skus={"SKU1"}
    )
    assert len(cleaned["line_items"]) == 1
    assert cleaned["line_items"][0]["quantity"] == 2.0


def test_confirm_builds_quote_priced_from_catalog(make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    inspection = _inspection(org)
    finding = create_finding(
        CreateFindingCommand(
            organization_id=org.id, inspection_id=inspection.id,
            title="Cracked shingles", category="roofing", severity="medium",
        )
    )
    CatalogItem.objects.create(
        organization=org, name="Roof shingle repair", sku="ROOF-REP",
        unit_price=Decimal("285.00"), finding_category="roofing",
    )
    # A suggestion the model would have produced (fake provider returns empty arrays).
    suggestion = AIRequest.objects.create(
        organization=org, inspection=inspection, kind=AIRequestKind.QUOTE_SUGGEST,
        model_name="fake", prompt_version="v1", input_hash="h",
        output_json={"line_items": [
            {"finding_id": str(finding.id), "catalog_sku": "ROOF-REP", "quantity": 2,
             "description": "Repair cracked shingles"}
        ]},
    )

    quote = create_quote_from_ai_request(
        request_id=suggestion.id, organization_id=org.id, accepted_by_id=owner.id
    )
    line = quote.line_items.get()
    assert line.unit_price == Decimal("285.00")   # price came from the catalog, not the model
    assert line.quantity == Decimal("2")
    assert line.finding_id == finding.id
    suggestion.refresh_from_db()
    assert suggestion.accepted is True
    assert Quote.objects.filter(inspection=inspection).count() == 1


def test_homeowner_narrative(make_org, make_user):
    org = make_org(make_user())
    inspection = _inspection(org)
    draft = homeowner_narrative(organization_id=org.id, inspection_id=inspection.id)
    assert draft.kind == AIRequestKind.HOMEOWNER_NARRATIVE
    assert draft.output_json["narrative"]
