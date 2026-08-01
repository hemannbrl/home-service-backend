"""Inspection status transitions.

The lifecycle is enforced in one place so no view, task, or serializer can move an
inspection through an illegal state change.
"""
from __future__ import annotations

from shared.exceptions import InvalidTransition

from .enums import InspectionStatus as S

# Allowed target statuses for each source status.
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    S.DRAFT: {S.SCHEDULED, S.IN_PROGRESS, S.CANCELLED},
    S.SCHEDULED: {S.IN_PROGRESS, S.CANCELLED},
    S.IN_PROGRESS: {S.SUBMITTED, S.CANCELLED},
    S.SUBMITTED: {S.UNDER_REVIEW, S.IN_PROGRESS, S.CANCELLED},
    S.UNDER_REVIEW: {S.APPROVED, S.IN_PROGRESS, S.CANCELLED},
    S.APPROVED: {S.PUBLISHED, S.UNDER_REVIEW},
    S.PUBLISHED: set(),
    S.CANCELLED: set(),
}


def can_transition(current: str, target: str) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, set())


def assert_can_transition(current: str, target: str) -> None:
    if not can_transition(current, target):
        raise InvalidTransition(
            f"Cannot move an inspection from '{current}' to '{target}'."
        )
