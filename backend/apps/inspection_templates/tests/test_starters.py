"""Starter-template library: listing, trade-matching, and usability."""
import pytest

from apps.inspection_templates.schema import validate_template_schema
from apps.inspection_templates.starter_templates import (
    STARTER_TEMPLATES,
    get_starter,
    list_starters,
)

pytestmark = pytest.mark.django_db


def test_every_starter_schema_is_valid():
    # Each starter must pass the same validator used at publish time.
    for starter in STARTER_TEMPLATES:
        validate_template_schema(starter["schema"])


def test_list_puts_matching_trade_first():
    items = list_starters(trade="hvac")
    assert items[0]["industry"] == "hvac"


def test_use_starter_creates_editable_draft(api_client, make_user, make_org):
    owner = make_user()
    org = make_org(owner, trade_type="roofing")
    api_client.force_authenticate(owner)

    # List is available and trade-matched.
    listing = api_client.get(f"/api/v1/organizations/{org.id}/starter-templates/")
    assert listing.status_code == 200
    assert listing.json()[0]["industry"] == "roofing"

    key = get_starter("roofing_standard")["key"]
    resp = api_client.post(f"/api/v1/organizations/{org.id}/starter-templates/{key}/use/")
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "draft"          # editable, not auto-published
    assert body["schema"]["sections"]         # pre-filled with the starter content
