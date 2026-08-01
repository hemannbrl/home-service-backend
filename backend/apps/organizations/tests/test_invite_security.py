"""EPIC-01 security tests for invites and member visibility (HSI-1, HSI-9, HSI-10)."""
import pytest

from apps.organizations.models import Membership

pytestmark = pytest.mark.django_db


def _add_member(org, user, slug):
    Membership.objects.create(
        organization=org, user=user, role=org.roles.get(slug=slug), status="active"
    )


def test_manager_cannot_invite_as_owner(api_client, make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    manager = make_user(email="manager@example.com")
    _add_member(org, manager, "manager")
    api_client.force_authenticate(manager)

    resp = api_client.post(
        f"/api/v1/organizations/{org.id}/members/",
        {"email": "victim@example.com", "role_slug": "owner"},
        format="json",
    )
    assert resp.status_code == 403  # HSI-1: cannot grant a role above your own
    assert not Membership.objects.filter(user__email="victim@example.com").exists()


def test_manager_can_invite_subordinate_role(api_client, make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    manager = make_user(email="manager@example.com")
    _add_member(org, manager, "manager")
    api_client.force_authenticate(manager)

    resp = api_client.post(
        f"/api/v1/organizations/{org.id}/members/",
        {"email": "newinspector@example.com", "role_slug": "inspector"},
        format="json",
    )
    assert resp.status_code == 201


def test_invited_user_is_inactive_until_accept(api_client, make_user, make_org):
    from django.contrib.auth import get_user_model

    owner = make_user()
    org = make_org(owner)
    api_client.force_authenticate(owner)
    api_client.post(
        f"/api/v1/organizations/{org.id}/members/",
        {"email": "invitee@example.com", "role_slug": "inspector"},
        format="json",
    )
    user = get_user_model().objects.get(email="invitee@example.com")
    assert user.is_active is False  # HSI-9
    assert not user.has_usable_password()


def test_member_view_required_to_list_members(api_client, make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    inspector = make_user(email="insp@example.com")
    _add_member(org, inspector, "inspector")  # inspector lacks member.view

    api_client.force_authenticate(inspector)
    assert api_client.get(f"/api/v1/organizations/{org.id}/members/").status_code == 403

    api_client.force_authenticate(owner)
    assert api_client.get(f"/api/v1/organizations/{org.id}/members/").status_code == 200
