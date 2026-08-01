"""Cross-tenant isolation for customers and properties."""
import pytest

from apps.customers.models import Customer
from apps.properties.models import Property

pytestmark = pytest.mark.django_db


@pytest.fixture
def two_orgs(make_user, make_org):
    ua, ub = make_user(email="a@example.com"), make_user(email="b@example.com")
    return ua, make_org(ua, name="A"), ub, make_org(ub, name="B")


def test_cannot_read_other_org_customer_list(api_client, two_orgs):
    ua, _oa, _ub, ob = two_orgs
    Customer.objects.create(organization=ob, name="B Customer")
    api_client.force_authenticate(ua)

    resp = api_client.get(f"/api/v1/organizations/{ob.id}/customers/")
    assert resp.status_code == 404


def test_cannot_retrieve_other_org_customer_by_id(api_client, two_orgs):
    ua, oa, _ub, ob = two_orgs
    b_customer = Customer.objects.create(organization=ob, name="B Customer")
    api_client.force_authenticate(ua)

    # Even scoped under org A's URL, the id belongs to B and must not resolve.
    resp = api_client.get(
        f"/api/v1/organizations/{oa.id}/customers/{b_customer.id}/"
    )
    assert resp.status_code == 404


def test_property_cannot_attach_other_org_customer(api_client, two_orgs):
    ua, oa, _ub, ob = two_orgs
    b_customer = Customer.objects.create(organization=ob, name="B Customer")
    api_client.force_authenticate(ua)

    resp = api_client.post(
        f"/api/v1/organizations/{oa.id}/properties/",
        {"customer": str(b_customer.id), "address_line1": "1 Main St"},
        format="json",
    )
    # B's customer is not in A's scoped queryset -> validation error.
    assert resp.status_code == 400
    assert not Property.objects.filter(customer=b_customer).exists()
