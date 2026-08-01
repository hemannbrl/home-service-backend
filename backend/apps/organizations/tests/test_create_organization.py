import pytest

from apps.organizations.enums import MembershipStatus
from apps.organizations.models import Membership, Role
from apps.organizations.permissions_registry import (
    DEFAULT_ROLE_PERMISSIONS,
    OWNER,
)

pytestmark = pytest.mark.django_db


def test_create_organization_seeds_system_roles(make_user, make_org):
    owner = make_user()
    org = make_org(owner)

    roles = Role.objects.filter(organization=org)
    assert roles.count() == len(DEFAULT_ROLE_PERMISSIONS)
    assert all(r.is_system for r in roles)


def test_creator_becomes_active_owner(make_user, make_org):
    owner = make_user()
    org = make_org(owner)

    membership = Membership.objects.get(organization=org, user=owner)
    assert membership.status == MembershipStatus.ACTIVE
    assert membership.role.slug == OWNER
    assert membership.has_permission("billing.manage")


def test_slug_is_unique_across_same_name(make_user, make_org):
    org1 = make_org(make_user(), name="Bright Homes")
    org2 = make_org(make_user(), name="Bright Homes")
    assert org1.slug != org2.slug
