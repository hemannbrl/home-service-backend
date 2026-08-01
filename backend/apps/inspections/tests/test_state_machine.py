import pytest

from apps.inspections.enums import InspectionStatus as S
from apps.inspections.state_machine import assert_can_transition, can_transition
from shared.exceptions import InvalidTransition


def test_valid_transitions():
    assert can_transition(S.DRAFT, S.IN_PROGRESS)
    assert can_transition(S.IN_PROGRESS, S.SUBMITTED)
    assert can_transition(S.UNDER_REVIEW, S.APPROVED)
    assert can_transition(S.APPROVED, S.PUBLISHED)


def test_illegal_transitions_rejected():
    assert not can_transition(S.DRAFT, S.PUBLISHED)
    assert not can_transition(S.PUBLISHED, S.IN_PROGRESS)
    assert not can_transition(S.SUBMITTED, S.PUBLISHED)


def test_assert_raises():
    with pytest.raises(InvalidTransition):
        assert_can_transition(S.DRAFT, S.APPROVED)
