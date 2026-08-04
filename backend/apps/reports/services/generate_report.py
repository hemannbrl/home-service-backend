"""Generate a report for an approved/published inspection."""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from django.db import transaction

from apps.inspections.enums import InspectionStatus
from apps.inspections.models import Inspection
from shared.exceptions import ConflictError, NotFound

from ..models import Report, ReportStatus
from ..snapshot import build_snapshot, render_html

# A report/PDF can be generated at any point to preview the current answers +
# findings — even a brand-new draft (produces a sparse preview). Only a cancelled
# inspection has nothing to report.
_GENERATABLE = {
    InspectionStatus.DRAFT,
    InspectionStatus.SCHEDULED,
    InspectionStatus.IN_PROGRESS,
    InspectionStatus.SUBMITTED,
    InspectionStatus.UNDER_REVIEW,
    InspectionStatus.APPROVED,
    InspectionStatus.PUBLISHED,
}


@dataclass(frozen=True)
class GenerateReportCommand:
    organization_id: UUID
    inspection_id: UUID
    regenerate: bool = False
    auto_send: bool = False


@transaction.atomic
def generate_report(command: GenerateReportCommand) -> Report:
    inspection = (
        Inspection.objects.select_for_update()
        .filter(id=command.inspection_id, organization_id=command.organization_id)
        .select_related("property", "customer", "organization")
        .prefetch_related("findings")
        .first()
    )
    if inspection is None:
        raise NotFound("Inspection not found.")
    if inspection.status not in _GENERATABLE:
        raise ConflictError("Start the inspection before generating a report.")

    last = Report.objects.filter(inspection=inspection).order_by("-version").first()

    # HSI-12: idempotent — a non-failed report already exists (whether created
    # manually or by the inspection_published signal), so don't spawn a duplicate
    # version unless the caller explicitly asks to regenerate.
    if last is not None and last.status != ReportStatus.FAILED and not command.regenerate:
        return last

    next_version = (last.version + 1) if last else 1

    snapshot = build_snapshot(inspection)
    html = render_html(snapshot)

    report = Report.objects.create(
        organization_id=command.organization_id,
        inspection=inspection,
        version=next_version,
        status=ReportStatus.GENERATING,
        snapshot_data=snapshot,
        html_snapshot=html,
        auto_send=command.auto_send,
    )

    from ..tasks import render_report_pdf

    transaction.on_commit(lambda: render_report_pdf.delay(str(report.id)))
    return report
