"""Grounding context for AI actions.

An action never queries the database itself — it receives a *context* object that
has already gathered the human-entered facts it is allowed to reason over. This
keeps grounding in one place (so drafts stay traceable and can't reference data
outside the inspection) and makes actions trivially unit-testable.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from apps.inspections.models import Inspection
from shared.exceptions import NotFound


@dataclass
class InspectionContext:
    """Everything an inspection-scoped action is allowed to reason over."""

    inspection: Inspection
    findings: list
    catalog: list = field(default_factory=list)  # populated only when needed (quotes)

    @property
    def organization_id(self) -> UUID:
        return self.inspection.organization_id

    @property
    def valid_finding_ids(self) -> set[str]:
        return {str(f.id) for f in self.findings}

    @property
    def catalog_by_sku(self) -> dict:
        return {c.sku: c for c in self.catalog if c.sku}


def build_inspection_context(
    *, organization_id: UUID, inspection_id: UUID, with_catalog: bool = False
) -> InspectionContext:
    inspection = (
        Inspection.objects.filter(id=inspection_id, organization_id=organization_id)
        .prefetch_related("findings", "responses")
        .select_related("property", "customer")
        .first()
    )
    if inspection is None:
        raise NotFound("Inspection not found.")
    catalog: list = []
    if with_catalog:
        from apps.quotes.models import CatalogItem

        catalog = list(
            CatalogItem.objects.filter(organization_id=organization_id, is_active=True)
        )
    return InspectionContext(
        inspection=inspection, findings=list(inspection.findings.all()), catalog=catalog
    )


@dataclass
class OrgContext:
    """Grounding for org-scoped actions with no inspection (intake, templates,
    marketing). The engine treats ``inspection`` as ``None``."""

    organization_id: UUID
    inspection = None


@dataclass
class ReportContext:
    """Grounding for homeowner-facing Q&A: a published report's inspection facts.

    The homeowner reaches this through a public token, so the answer must be
    grounded strictly in their own report — never other data.
    """

    report: object
    inspection: Inspection
    findings: list

    @property
    def organization_id(self) -> UUID:
        return self.report.organization_id


def build_report_context_from_token(token: str) -> ReportContext:
    from apps.reports.services.public_access import resolve_public_report

    report = resolve_public_report(token)  # raises NotFound on bad/expired/revoked token
    inspection = (
        Inspection.objects.filter(id=report.inspection_id)
        .prefetch_related("findings")
        .select_related("property", "customer")
        .first()
    )
    return ReportContext(
        report=report,
        inspection=inspection,
        findings=list(inspection.findings.all()) if inspection else [],
    )
