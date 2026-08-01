"""Cross-organization queries for the client portal, scoped by account email.

A client account is a User with no org membership. They see every Customer record
(across all inspectors' organizations) that shares their email — and the reports,
quotes, inspections, and conversations attached to those records.

NOTE: linkage is by email only. Production should verify the email at signup so a
client can't claim another person's records by registering their address.
"""
from __future__ import annotations

from apps.customers.models import Customer
from apps.inspections.models import Inspection
from apps.quotes.models import Quote
from apps.reports.models import Report, ReportStatus


def _email(user) -> str:
    return (getattr(user, "email", "") or "").strip()


def _verified(user) -> bool:
    # Cross-org data is keyed by email, so only expose it once the email is
    # verified — otherwise registering with someone else's address would leak it.
    return bool(getattr(user, "email_verified", False))


def my_inspections(user):
    if not _verified(user):
        return Inspection.objects.none()
    return (
        Inspection.objects.filter(customer__email__iexact=_email(user))
        .select_related("organization", "property", "customer")
        .order_by("-created_at")
    )


def my_reports(user):
    if not _verified(user):
        return Report.objects.none()
    return (
        Report.objects.filter(
            status=ReportStatus.PUBLISHED,
            inspection__customer__email__iexact=_email(user),
        )
        .select_related("organization", "inspection__customer", "inspection__property")
        .order_by("-published_at")
    )


def my_quotes(user):
    if not _verified(user):
        return Quote.objects.none()
    return (
        Quote.objects.filter(customer__email__iexact=_email(user))
        .select_related("organization", "customer")
        .prefetch_related("line_items")
        .order_by("-created_at")
    )


def connected_org_ids(user):
    if not _verified(user):
        return set()
    return set(
        Customer.objects.filter(email__iexact=_email(user)).values_list(
            "organization_id", flat=True
        )
    )


def owns_report(user, report: Report) -> bool:
    if not _verified(user):
        return False
    return (getattr(report.inspection.customer, "email", "") or "").lower() == _email(user).lower()


def owns_quote(user, quote: Quote) -> bool:
    if not _verified(user):
        return False
    return (getattr(quote.customer, "email", "") or "").lower() == _email(user).lower()
