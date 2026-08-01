"""Deleting an organization cascades all tenant data and is owner-gated."""
import pytest

from apps.customers.models import Customer
from apps.inspection_templates.services.manage_template import (
    CreateTemplateCommand,
    create_template,
    publish_version,
)
from apps.inspections.models import Inspection
from apps.inspections.services.create_inspection import (
    CreateInspectionCommand,
    create_inspection,
)
from apps.organizations.models import Membership, Organization
from apps.properties.models import Property

pytestmark = pytest.mark.django_db

SCHEMA = {"sections": [{"key": "s", "title": "S", "fields": [{"key": "ok", "type": "boolean", "label": "OK?"}]}]}


def _seed(org):
    customer = Customer.objects.create(organization=org, name="Jane")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(CreateTemplateCommand(organization_id=org.id, name="T", schema=SCHEMA)).id,
        organization_id=org.id,
    )
    create_inspection(CreateInspectionCommand(organization_id=org.id, property_id=prop.id, template_version_id=version.id))


def test_owner_can_delete_org_and_cascade(api_client, make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    _seed(org)
    org_id = org.id

    api_client.force_authenticate(owner)
    resp = api_client.delete(f"/api/v1/organizations/{org_id}/")
    assert resp.status_code == 204
    assert not Organization.objects.filter(id=org_id).exists()
    assert not Inspection.objects.filter(organization_id=org_id).exists()
    assert not Customer.objects.filter(organization_id=org_id).exists()


def test_non_admin_member_cannot_delete(api_client, make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    inspector = make_user(email="insp@example.com")
    Membership.objects.create(organization=org, user=inspector, role=org.roles.get(slug="inspector"), status="active")

    api_client.force_authenticate(inspector)
    resp = api_client.delete(f"/api/v1/organizations/{org.id}/")
    assert resp.status_code == 403
    assert Organization.objects.filter(id=org.id).exists()


def test_non_member_gets_404(api_client, make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    outsider = make_user(email="out@example.com")
    make_org(outsider, name="Other")

    api_client.force_authenticate(outsider)
    resp = api_client.delete(f"/api/v1/organizations/{org.id}/")
    assert resp.status_code == 404  # not in the outsider's queryset
    assert Organization.objects.filter(id=org.id).exists()
