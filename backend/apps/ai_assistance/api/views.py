from rest_framework import status
from rest_framework.response import Response

from shared.tenancy import TenantAPIView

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
