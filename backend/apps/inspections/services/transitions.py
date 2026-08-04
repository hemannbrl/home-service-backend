"""Lifecycle transition services for an inspection.

Each transition validates the state machine, updates timestamps/actor fields, and
fires domain signals on commit so downstream work runs only after the change is
durable.
"""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from shared.events import record_event
from shared.exceptions import ConflictError, NotFound

from ..enums import InspectionStatus
from ..events import inspection_approved, inspection_published, inspection_submitted
from ..models import Inspection
from ..state_machine import assert_can_transition
from ..validation import validate_required_media, validate_required_responses


@dataclass(frozen=True)
class InspectionActionCommand:
    inspection_id: UUID
    organization_id: UUID
    actor_id: UUID | None = None


def _locked(command: InspectionActionCommand) -> Inspection:
    inspection = (
        Inspection.objects.select_for_update()
        .filter(id=command.inspection_id, organization_id=command.organization_id)
        .first()
    )
    if inspection is None:
        raise NotFound("Inspection not found.")
    return inspection


@transaction.atomic
def submit_inspection(command: InspectionActionCommand) -> Inspection:
    inspection = _locked(command)
    assert_can_transition(inspection.status, InspectionStatus.SUBMITTED)

    validate_required_responses(inspection)
    validate_required_media(inspection)

    inspection.status = InspectionStatus.SUBMITTED
    inspection.completed_at = timezone.now()
    inspection.completed_by_id = command.actor_id
    inspection.save(update_fields=["status", "completed_at", "completed_by", "updated_at"])

    # Durable notification via the transactional outbox.
    record_event(
        event_type="inspection.submitted",
        payload={"inspection_id": str(inspection.id)},
        organization_id=inspection.organization_id,
    )
    transaction.on_commit(
        lambda: inspection_submitted.send(sender=Inspection, inspection_id=inspection.id)
    )
    return inspection


@transaction.atomic
def start_review(command: InspectionActionCommand) -> Inspection:
    inspection = _locked(command)
    assert_can_transition(inspection.status, InspectionStatus.UNDER_REVIEW)
    inspection.status = InspectionStatus.UNDER_REVIEW
    inspection.save(update_fields=["status", "updated_at"])
    return inspection


@transaction.atomic
def approve_inspection(command: InspectionActionCommand) -> Inspection:
    inspection = _locked(command)
    assert_can_transition(inspection.status, InspectionStatus.APPROVED)
    inspection.status = InspectionStatus.APPROVED
    inspection.reviewed_at = timezone.now()
    inspection.reviewed_by_id = command.actor_id
    inspection.save(update_fields=["status", "reviewed_at", "reviewed_by", "updated_at"])

    transaction.on_commit(
        lambda: inspection_approved.send(sender=Inspection, inspection_id=inspection.id)
    )
    return inspection


@transaction.atomic
def publish_inspection(command: InspectionActionCommand) -> Inspection:
    """Mark an approved inspection published.

    Report generation is triggered by the ``inspection_published`` signal in the
    reports phase; this service only owns the state transition.
    """
    inspection = _locked(command)
    assert_can_transition(inspection.status, InspectionStatus.PUBLISHED)
    inspection.status = InspectionStatus.PUBLISHED
    inspection.published_at = timezone.now()
    inspection.save(update_fields=["status", "published_at", "updated_at"])

    transaction.on_commit(
        lambda: inspection_published.send(sender=Inspection, inspection_id=inspection.id)
    )
    return inspection


@transaction.atomic
def cancel_inspection(command: InspectionActionCommand) -> Inspection:
    inspection = _locked(command)
    assert_can_transition(inspection.status, InspectionStatus.CANCELLED)
    inspection.status = InspectionStatus.CANCELLED
    inspection.save(update_fields=["status", "updated_at"])
    return inspection


@transaction.atomic
def reopen_for_edits(command: InspectionActionCommand) -> Inspection:
    """Send a submitted/under-review inspection back to the inspector."""
    inspection = _locked(command)
    assert_can_transition(inspection.status, InspectionStatus.IN_PROGRESS)
    inspection.status = InspectionStatus.IN_PROGRESS
    inspection.save(update_fields=["status", "updated_at"])
    return inspection


@transaction.atomic
def send_to_client(command: InspectionActionCommand) -> Inspection:
    """FLOW-4: one-click finalize — advance the inspection all the way to published.

    Validates required fields (via submit), then walks submit → review → approve →
    publish. Publishing triggers report generation + homeowner email + quote draft.
    Idempotent: an already-published inspection is returned unchanged.
    """
    inspection = _locked(command)
    if inspection.status == InspectionStatus.PUBLISHED:
        return inspection

    # The report must be generated AND reviewed before it can go to the client.
    from apps.reports.services.publish_report import latest_reviewable_report

    latest = latest_reviewable_report(
        inspection_id=inspection.id, organization_id=inspection.organization_id
    )
    if latest is None or latest.reviewed_at is None:
        raise ConflictError("Generate and review the report before sending it to the client.")

    # The state machine requires in_progress before submit; a one-click send from a
    # brand-new draft/scheduled inspection must pass through in_progress first.
    if inspection.status in (InspectionStatus.DRAFT, InspectionStatus.SCHEDULED):
        inspection.status = InspectionStatus.IN_PROGRESS
        if inspection.started_at is None:
            inspection.started_at = timezone.now()
        inspection.save(update_fields=["status", "started_at", "updated_at"])

    if _locked(command).status == InspectionStatus.IN_PROGRESS:
        submit_inspection(command)
    if _locked(command).status == InspectionStatus.SUBMITTED:
        start_review(command)
    if _locked(command).status == InspectionStatus.UNDER_REVIEW:
        approve_inspection(command)
    if _locked(command).status == InspectionStatus.APPROVED:
        publish_inspection(command)
    return _locked(command)
