"""Tenant-isolation guarantees at the API boundary.

These prove the core promise: a member of organization A can never read or act on
organization B's data, and non-membership is indistinguishable from non-existence.
"""
import pytest

from apps.organizations.models import Membership
from apps.organizations.permissions_registry import INSPECTOR

pytestmark = pytest.mark.django_db


@pytest.fixture
def two_orgs(make_user, make_org):
    user_a = make_user(email="a@example.com")
    user_b = make_user(email="b@example.com")
    org_a = make_org(user_a, name="Org A")
    org_b = make_org(user_b, name="Org B")
    return user_a, org_a, user_b, org_b


def test_member_cannot_retrieve_other_org(api_client, two_orgs):
    user_a, org_a, user_b, org_b = two_orgs
    api_client.force_authenticate(user_a)

    resp = api_client.get(f"/api/v1/organizations/{org_b.id}/")
    assert resp.status_code == 404


def test_member_cannot_list_other_org_members(api_client, two_orgs):
    user_a, org_a, user_b, org_b = two_orgs
    api_client.force_authenticate(user_a)

    resp = api_client.get(f"/api/v1/organizations/{org_b.id}/members/")
    assert resp.status_code == 404


def test_member_cannot_invite_into_other_org(api_client, two_orgs):
    user_a, org_a, user_b, org_b = two_orgs
    api_client.force_authenticate(user_a)

    resp = api_client.post(
        f"/api/v1/organizations/{org_b.id}/members/",
        {"email": "intruder@example.com", "role_slug": "inspector"},
        format="json",
    )
    assert resp.status_code == 404
    assert not Membership.objects.filter(
        organization=org_b, user__email="intruder@example.com"
    ).exists()


def test_own_org_list_excludes_other_orgs(api_client, two_orgs):
    user_a, org_a, user_b, org_b = two_orgs
    api_client.force_authenticate(user_a)

    resp = api_client.get("/api/v1/organizations/")
    assert resp.status_code == 200
    ids = {row["id"] for row in resp.json()["results"]}
    assert str(org_a.id) in ids
    assert str(org_b.id) not in ids


def test_anonymous_cannot_access_org(api_client, two_orgs):
    _, org_a, _, _ = two_orgs
    resp = api_client.get(f"/api/v1/organizations/{org_a.id}/")
    assert resp.status_code in (401, 403)


def test_permissionless_role_cannot_invite(api_client, make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    inspector = make_user(email="inspector@example.com")
    inspector_role = org.roles.get(slug=INSPECTOR)
    Membership.objects.create(
        organization=org, user=inspector, role=inspector_role, status="active"
    )

    api_client.force_authenticate(inspector)
    resp = api_client.post(
        f"/api/v1/organizations/{org.id}/members/",
        {"email": "new@example.com", "role_slug": "inspector"},
        format="json",
    )
    assert resp.status_code == 403
