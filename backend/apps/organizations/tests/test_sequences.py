"""HSI-11: per-org sequence allocation."""
import pytest

from apps.organizations.sequences import next_sequence_value

pytestmark = pytest.mark.django_db


def test_sequence_is_monotonic_per_key(make_user, make_org):
    org = make_org(make_user())
    values = [next_sequence_value(organization_id=org.id, key="inspection") for _ in range(3)]
    assert values == [1, 2, 3]


def test_sequences_are_isolated_by_key_and_org(make_user, make_org):
    org_a = make_org(make_user(), name="A")
    org_b = make_org(make_user(), name="B")
    assert next_sequence_value(organization_id=org_a.id, key="inspection") == 1
    assert next_sequence_value(organization_id=org_a.id, key="quote") == 1  # different key
    assert next_sequence_value(organization_id=org_b.id, key="inspection") == 1  # different org
    assert next_sequence_value(organization_id=org_a.id, key="inspection") == 2
