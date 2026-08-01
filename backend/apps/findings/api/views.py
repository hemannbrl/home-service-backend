from rest_framework import status
from rest_framework.response import Response

from shared.exceptions import NotFound
from shared.tenancy import TenantAPIView

from ..models import Finding
from ..services.manage_finding import CreateFindingCommand, create_finding
from .serializers import CreateFindingSerializer, FindingSerializer


class FindingListView(TenantAPIView):
    required_permissions = {"GET": "inspection.view", "POST": "inspection.review"}

    def get(self, request, organization_id, inspection_id):
        findings = Finding.objects.filter(
            organization=self.organization, inspection_id=inspection_id
        )
        return Response(FindingSerializer(findings, many=True).data)

    def post(self, request, organization_id, inspection_id):
        serializer = CreateFindingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        finding = create_finding(
            CreateFindingCommand(
                organization_id=self.organization.id,
                inspection_id=inspection_id,
                **serializer.validated_data,
            )
        )
        return Response(FindingSerializer(finding).data, status=status.HTTP_201_CREATED)


class FindingDetailView(TenantAPIView):
    required_permission = "inspection.review"

    def patch(self, request, organization_id, inspection_id, finding_id):
        finding = Finding.objects.filter(
            organization=self.organization, inspection_id=inspection_id, id=finding_id
        ).first()
        if finding is None:
            raise NotFound("Finding not found.")
        serializer = FindingSerializer(finding, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, organization_id, inspection_id, finding_id):
        deleted, _ = Finding.objects.filter(
            organization=self.organization, inspection_id=inspection_id, id=finding_id
        ).delete()
        if not deleted:
            raise NotFound("Finding not found.")
        return Response(status=status.HTTP_204_NO_CONTENT)
