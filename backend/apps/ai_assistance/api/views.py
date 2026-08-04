from rest_framework import status
from rest_framework.response import Response

from apps.findings.api.serializers import FindingSerializer
from shared.tenancy import TenantAPIView

from ..services.field_capture import (
    create_finding_from_ai_request,
    draft_finding_from_note,
    rewrite_finding,
)
from ..services.generate_summary import (
    GenerateSummaryCommand,
    accept_ai_request,
    generate_summary,
)
from .serializers import AIRequestSerializer


class GenerateSummaryView(TenantAPIView):
    # Drafting report content is part of the review workflow.
    required_permission = "inspection.review"

    def post(self, request, organization_id, inspection_id):
        ai_request = generate_summary(
            GenerateSummaryCommand(
                organization_id=self.organization.id,
                inspection_id=inspection_id,
                requested_by_id=request.user.id,
            )
        )
        return Response(
            AIRequestSerializer(ai_request).data, status=status.HTTP_201_CREATED
        )


class AcceptAIRequestView(TenantAPIView):
    required_permission = "inspection.review"

    def post(self, request, organization_id, request_id):
        ai_request = accept_ai_request(
            request_id=request_id,
            organization_id=self.organization.id,
            accepted_by_id=request.user.id,
        )
        return Response(AIRequestSerializer(ai_request).data)


class DraftFindingView(TenantAPIView):
    """Draft a structured finding from a raw note (voice-transcribed or typed)."""

    required_permission = "inspection.review"

    def post(self, request, organization_id, inspection_id):
        ai_request = draft_finding_from_note(
            organization_id=self.organization.id,
            inspection_id=inspection_id,
            note=request.data.get("note", ""),
            requested_by_id=request.user.id,
        )
        return Response(AIRequestSerializer(ai_request).data, status=status.HTTP_201_CREATED)


class RewriteFindingView(TenantAPIView):
    """Rewrite a rough finding into clean customer-facing language."""

    required_permission = "inspection.review"

    def post(self, request, organization_id, inspection_id):
        ai_request = rewrite_finding(
            organization_id=self.organization.id,
            inspection_id=inspection_id,
            title=request.data.get("title", ""),
            note=request.data.get("note", ""),
            requested_by_id=request.user.id,
        )
        return Response(AIRequestSerializer(ai_request).data, status=status.HTTP_201_CREATED)


class ConfirmFindingDraftView(TenantAPIView):
    """Confirm a finding draft (with optional edits) into a real finding."""

    required_permission = "inspection.review"

    def post(self, request, organization_id, request_id):
        finding = create_finding_from_ai_request(
            request_id=request_id,
            organization_id=self.organization.id,
            accepted_by_id=request.user.id,
            overrides=request.data.get("overrides") or None,
        )
        return Response(FindingSerializer(finding).data, status=status.HTTP_201_CREATED)
