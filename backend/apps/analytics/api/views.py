"""GROW-3: organization analytics / BI summary."""
from datetime import timedelta

from django.db.models import Count, Sum
from django.utils import timezone
from rest_framework.response import Response

from shared.tenancy import TenantAPIView


class AnalyticsView(TenantAPIView):
    required_permission = "inspection.view"

    def get(self, request, organization_id):
        from apps.inspections.models import Inspection
        from apps.quotes.models import Quote, QuoteStatus
        from apps.reports.models import Report, ReportStatus

        org = self.organization
        since_30 = timezone.now() - timedelta(days=30)

        inspections = Inspection.objects.filter(organization=org)
        by_status = dict(inspections.values_list("status").annotate(n=Count("id")))
        published = Report.objects.filter(organization=org, status=ReportStatus.PUBLISHED).count()

        quotes = Quote.objects.filter(organization=org)
        sent = quotes.filter(status__in=[QuoteStatus.SENT, QuoteStatus.APPROVED, QuoteStatus.DECLINED]).count()
        approved = quotes.filter(status=QuoteStatus.APPROVED).count()
        declined = quotes.filter(status=QuoteStatus.DECLINED).count()
        revenue = quotes.filter(status=QuoteStatus.APPROVED).aggregate(t=Sum("total"))["t"] or 0

        # Conversion funnel.
        funnel = {
            "inspections": inspections.count(),
            "reports_published": published,
            "quotes_sent": sent,
            "quotes_approved": approved,
        }

        return Response({
            "inspections": {
                "total": inspections.count(),
                "last_30_days": inspections.filter(created_at__gte=since_30).count(),
                "by_status": by_status,
            },
            "reports_published": published,
            "quotes": {
                "sent": sent, "approved": approved, "declined": declined,
                "approval_rate": round(approved / sent * 100) if sent else 0,
            },
            "revenue": {"approved_total": str(revenue), "currency": "USD"},
            "funnel": funnel,
            "reviews": self._reviews(org),
        })

    def _reviews(self, org):
        from apps.reviews.services import review_summary
        return review_summary(org)
