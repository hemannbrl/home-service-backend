from rest_framework import status
from rest_framework.response import Response

from shared.exceptions import NotFound
from shared.tenancy import TenantAPIView

from ..models import Report
from ..services.generate_report import GenerateReportCommand, generate_report
from ..services.messaging import (
    InspectorReplyCommand,
    latest_published_report,
    post_inspector_reply,
)
from ..services.publish_report import publish_report, revoke_public_access
from .serializers import ReportCommentSerializer, ReportSerializer


class InspectionReportsView(TenantAPIView):
    required_permissions = {"GET": "report.view_all", "POST": "inspection.publish"}

    def get(self, request, organization_id, inspection_id):
        reports = Report.objects.filter(
            organization=self.organization, inspection_id=inspection_id
        )
        return self.paginated(reports, ReportSerializer)

    def post(self, request, organization_id, inspection_id):
        # Explicit "Generate PDF" always builds a fresh version so it reflects the
        # current answers + findings (auto-generation on publish stays idempotent).
        report = generate_report(
            GenerateReportCommand(
                organization_id=self.organization.id,
                inspection_id=inspection_id,
                regenerate=True,
            )
        )
        return Response(ReportSerializer(report).data, status=status.HTTP_201_CREATED)


class ReportDetailView(TenantAPIView):
    required_permission = "report.view_all"

    def get(self, request, organization_id, report_id):
        report = Report.objects.filter(
            id=report_id, organization=self.organization
        ).first()
        if report is None:
            raise NotFound("Report not found.")
        return Response(ReportSerializer(report).data)


class InspectionMessagesView(TenantAPIView):
    """The report conversation for an inspection: thread + receipt status (GET),
    and the inspector's reply (POST), which emails the client a fresh report link."""

    required_permissions = {"GET": "report.view_all", "POST": "report.view_all"}

    def get(self, request, organization_id, inspection_id):
        report = latest_published_report(
            inspection_id=inspection_id, organization_id=self.organization.id
        )
        if report is None:
            return Response({"report_id": None, "receipt_confirmed_at": None, "messages": []})
        confirmed = (
            report.access_logs.filter(action="confirm_receipt").order_by("-created_at").first()
        )
        return Response({
            "report_id": str(report.id),
            "receipt_confirmed_at": confirmed.created_at if confirmed else None,
            "messages": ReportCommentSerializer(report.comments.all(), many=True).data,
        })

    def post(self, request, organization_id, inspection_id):
        body = (request.data.get("body") or "").strip()
        if not body:
            return Response({"detail": "Message body is required."}, status=status.HTTP_400_BAD_REQUEST)
        name = (getattr(request.user, "full_name", "") or getattr(request.user, "email", "") or "Inspector")
        comment = post_inspector_reply(
            InspectorReplyCommand(
                inspection_id=inspection_id,
                organization_id=self.organization.id,
                author_name=name,
                body=body,
            )
        )
        return Response(ReportCommentSerializer(comment).data, status=status.HTTP_201_CREATED)


class ReportShareView(TenantAPIView):
    """INSP-2: share a report with an agent (own token); list shares."""

    required_permissions = {"GET": "report.view_all", "POST": "inspection.publish"}

    def get(self, request, organization_id, report_id):
        from ..models import ReportShare

        shares = ReportShare.objects.filter(report_id=report_id, report__organization=self.organization)
        return Response([
            {"id": str(s.id), "name": s.name, "email": s.email, "role": s.role, "created_at": s.created_at}
            for s in shares
        ])

    def post(self, request, organization_id, report_id):
        from ..services.share import share_report

        share = share_report(
            report_id=report_id, organization_id=self.organization.id,
            name=request.data.get("name", ""), email=request.data.get("email", ""),
        )
        return Response({"id": str(share.id), "email": share.email}, status=status.HTTP_201_CREATED)


class ReportPublishView(TenantAPIView):
    required_permission = "inspection.publish"

    def post(self, request, organization_id, report_id):
        result = publish_report(report_id=report_id, organization_id=self.organization.id)
        data = ReportSerializer(result.report).data
        # The raw token is returned exactly once, at publish time.
        data["public_url"] = result.public_url
        return Response(data)


class ReportRevokeView(TenantAPIView):
    required_permission = "inspection.publish"

    def post(self, request, organization_id, report_id):
        report = revoke_public_access(
            report_id=report_id, organization_id=self.organization.id
        )
        return Response(ReportSerializer(report).data)


class ReportReviewView(TenantAPIView):
    """Record that the inspector reviewed this report (gates Send to client)."""

    required_permission = "inspection.view"

    def post(self, request, organization_id, report_id):
        from ..services.publish_report import mark_report_reviewed

        report = mark_report_reviewed(
            report_id=report_id, organization_id=self.organization.id, user_id=request.user.id
        )
        return Response(ReportSerializer(report).data)
