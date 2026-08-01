"""Resolve and log public report access by token."""
from __future__ import annotations

from django.utils import timezone

from shared.exceptions import NotFound

from ..models import Report, ReportAccessLog, ReportStatus
from ..tokens import hash_token


def resolve_public_report(token: str) -> Report:
    """Return the published report for a raw token, or 404.

    Any failure — unknown token, unpublished, revoked, expired — raises the same
    NotFound so the portal never distinguishes between them.
    """
    if not token:
        raise NotFound("Report not found.")
    hashed = hash_token(token)
    report = Report.objects.filter(
        public_token_hash=hashed, status=ReportStatus.PUBLISHED
    ).select_related("organization").first()
    if report is None:
        # INSP-2: an agent share is its own token pointing at the same report, so
        # sharing never rotates or affects the homeowner's original link.
        from ..models import ReportShare

        share = ReportShare.objects.filter(token_hash=hashed).select_related(
            "report__organization"
        ).first()
        if share is not None and share.report.status == ReportStatus.PUBLISHED:
            report = share.report
    if report is None or report.public_revoked:
        raise NotFound("Report not found.")
    if report.public_expires_at and report.public_expires_at < timezone.now():
        raise NotFound("Report not found.")
    return report


def log_access(report: Report, *, action: str, request) -> None:
    from shared.net import get_client_ip

    ReportAccessLog.objects.create(
        report=report,
        action=action,
        ip_address=get_client_ip(request),
        user_agent=request.META.get("HTTP_USER_AGENT", "")[:300],
    )
