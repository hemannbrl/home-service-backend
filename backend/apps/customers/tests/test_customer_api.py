import pytest

from apps.customers.models import Customer

pytestmark = pytest.mark.django_db


def test_create_and_list_customer(api_client, make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    api_client.force_authenticate(owner)

    resp = api_client.post(
        f"/api/v1/organizations/{org.id}/customers/",
        {"name": "Jane Homeowner", "email": "jane@example.com"},
        format="json",
    )
    assert resp.status_code == 201
    customer_id = resp.json()["id"]

    listing = api_client.get(f"/api/v1/organizations/{org.id}/customers/")
    assert listing.status_code == 200
    ids = {c["id"] for c in listing.json()["results"]}
    assert customer_id in ids

    created = Customer.objects.get(id=customer_id)
    assert created.organization_id == org.id


def test_search_customer_by_name(api_client, make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    api_client.force_authenticate(owner)
    Customer.objects.create(organization=org, name="Alice Anderson")
    Customer.objects.create(organization=org, name="Bob Brown")

    resp = api_client.get(f"/api/v1/organizations/{org.id}/customers/?q=alice")
    names = [c["name"] for c in resp.json()["results"]]
    assert names == ["Alice Anderson"]


def test_inspector_cannot_create_customer(api_client, make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    inspector = make_user(email="insp@example.com")
    from apps.organizations.models import Membership

    Membership.objects.create(
        organization=org,
        user=inspector,
        role=org.roles.get(slug="inspector"),
        status="active",
    )
    api_client.force_authenticate(inspector)

    resp = api_client.post(
        f"/api/v1/organizations/{org.id}/customers/",
        {"name": "Should Fail"},
        format="json",
    )
    assert resp.status_code == 403
