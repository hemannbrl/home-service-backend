"""Client portal API — cross-organization, authenticated as the client (a user
with no org membership). Everything is scoped to the account email by the
selectors, so a client sees only their own records across all inspectors.
"""
from __future__ import annotations

from django.http import Http404, HttpResponseRedirect
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.quotes.api.serializers import QuoteSerializer
from apps.quotes.models import Quote
from apps.reports.api.serializers import ReportCommentSerializer
from apps.reports.models import Report, ReportComment

from .. import selectors


def _report_row(r: Report) -> dict:
    last_reply = (
        r.comments.filter(author_role=ReportComment.INSPECTOR)
        .order_by("-created_at")
        .values_list("created_at", flat=True)
        .first()
    )
    return {
        "id": str(r.id),
        "organization": r.organization.name,
        "trade_type": r.organization.trade_type,
        "reference": r.inspection.reference,
        "property_address": getattr(r.inspection.property, "address_line1", ""),
        "published_at": r.published_at,
        # Latest inspector reply — the SPA compares this to a locally-stored
        # "last seen" time to show an unread badge.
        "last_reply_at": last_reply,
    }


class PortalSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from apps.organizations.models import Organization

        orgs = Organization.objects.filter(id__in=selectors.connected_org_ids(request.user))
        return Response({
            "name": request.user.full_name or request.user.email,
            "email": request.user.email,
            "counts": {
                "reports": selectors.my_reports(request.user).count(),
                "quotes": selectors.my_quotes(request.user).count(),
                "inspections": selectors.my_inspections(request.user).count(),
            },
            "organizations": [
                {"id": str(o.id), "name": o.name, "trade_type": o.trade_type} for o in orgs
            ],
        })


class PortalReportsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response([_report_row(r) for r in selectors.my_reports(request.user)])


class PortalReportDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, request, report_id):
        report = (
            Report.objects.select_related("organization", "inspection__customer", "inspection__property")
            .filter(id=report_id)
            .first()
        )
        if report is None or not selectors.owns_report(request.user, report):
            raise Http404
        return report

    def get(self, request, report_id):
        report = self._get(request, report_id)
        # Opening the report confirms receipt automatically (record once).
        from apps.reports.services.public_access import log_access

        if not report.access_logs.filter(action="confirm_receipt").exists():
            log_access(report, action="confirm_receipt", request=request)
        pdf_url = None
        if report.pdf_storage_key:
            pdf_url = request.build_absolute_uri(f"/api/v1/portal/reports/{report.id}/pdf/")
        return Response({
            **_report_row(report),
            "snapshot_data": report.snapshot_data,
            "pdf_url": pdf_url,
            "messages": ReportCommentSerializer(report.comments.all(), many=True).data,
        })


class PortalReportPdfView(PortalReportDetailView):
    def get(self, request, report_id):
        report = self._get(request, report_id)
        if not report.pdf_storage_key:
            raise Http404
        from shared.storage import get_storage

        return HttpResponseRedirect(
            get_storage().generate_download_url(storage_key=report.pdf_storage_key, expires_in=120)
        )


class PortalReportMessagesView(PortalReportDetailView):
    def post(self, request, report_id):
        report = self._get(request, report_id)
        body = (request.data.get("body") or "").strip()
        if not body:
            return Response({"detail": "Message body is required."}, status=400)
        comment = ReportComment.objects.create(
            report=report,
            author_name=request.user.full_name or request.user.email,
            body=body,
            author_role=ReportComment.CLIENT,
        )
        return Response(ReportCommentSerializer(comment).data, status=201)


class PortalQuotesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = []
        for q in selectors.my_quotes(request.user):
            data = QuoteSerializer(q).data
            data["organization"] = q.organization.name
            rows.append(data)
        return Response(rows)


class PortalQuoteDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, request, quote_id):
        quote = Quote.objects.select_related("organization", "customer").filter(id=quote_id).first()
        if quote is None or not selectors.owns_quote(request.user, quote):
            raise Http404
        return quote

    def get(self, request, quote_id):
        quote = self._get(request, quote_id)
        data = QuoteSerializer(quote).data
        data["organization"] = quote.organization.name
        return Response(data)

    def post(self, request, quote_id):
        """Approve or decline the quote (row-locked to avoid a double-submit race)."""
        from django.db import transaction
        from django.utils import timezone

        from apps.quotes.models import Quote, QuoteStatus

        approve = bool(request.data.get("approve", False))
        with transaction.atomic():
            quote = Quote.objects.select_for_update().select_related("organization", "customer").filter(id=quote_id).first()
            if quote is None or not selectors.owns_quote(request.user, quote):
                raise Http404
            if quote.status != QuoteStatus.SENT:
                return Response({"detail": "This quote can no longer be responded to."}, status=409)
            quote.status = QuoteStatus.APPROVED if approve else QuoteStatus.DECLINED
            fields = ["status", "updated_at"]
            if approve:
                quote.approved_at = timezone.now()
                fields.append("approved_at")
            quote.save(update_fields=fields)
        data = QuoteSerializer(quote).data
        data["organization"] = quote.organization.name
        return Response(data)


class PortalInspectionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response([
            {
                "id": str(i.id),
                "reference": i.reference,
                "status": i.status,
                "organization": i.organization.name,
                "property_address": getattr(i.property, "address_line1", ""),
                "created_at": i.created_at,
            }
            for i in selectors.my_inspections(request.user)
        ])


class PortalDirectoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from apps.organizations.models import Organization

        connected = selectors.connected_org_ids(request.user)
        return Response([
            {
                "id": str(o.id),
                "name": o.name,
                "trade_type": o.trade_type,
                "connected": o.id in connected,
            }
            for o in Organization.objects.all()
        ])


class PortalContactView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, org_id):
        """Connect with an inspector: register as a customer of their org."""
        from apps.customers.models import Customer
        from apps.organizations.models import Organization

        # BUG-7: don't let an unverified email seed customer records into orgs.
        if not getattr(request.user, "email_verified", False):
            return Response({"detail": "Verify your email before connecting with an inspector."}, status=403)

        org = Organization.objects.filter(id=org_id).first()
        if org is None:
            raise Http404
        customer, created = Customer.objects.get_or_create(
            organization=org,
            email=request.user.email,
            defaults={"name": request.user.full_name or request.user.email},
        )
        return Response(
            {"connected": True, "created": created, "organization": org.name},
            status=201 if created else 200,
        )
