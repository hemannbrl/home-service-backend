from rest_framework import status
from rest_framework.response import Response

from shared.exceptions import NotFound, PermissionDenied
from shared.tenancy import TenantAPIView

from ..models import MediaAsset
from ..services.complete_upload import complete_upload
from ..services.request_upload import RequestUploadCommand, request_upload
from .serializers import MediaAssetSerializer, RequestUploadSerializer


class MediaListView(TenantAPIView):
    required_permissions = {"GET": "inspection.view", "POST": "inspection.complete"}

    def get(self, request, organization_id):
        assets = MediaAsset.objects.filter(organization=self.organization)
        inspection_id = request.query_params.get("inspection")
        if inspection_id:
            assets = assets.filter(inspection_id=inspection_id)
        return self.paginated(assets, MediaAssetSerializer)

    def post(self, request, organization_id):
        serializer = RequestUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        asset, presigned = request_upload(
            RequestUploadCommand(
                organization_id=self.organization.id,
                uploaded_by_id=request.user.id,
                filename=data["filename"],
                content_type=data["content_type"],
                size_bytes=data["size_bytes"],
                inspection_id=data.get("inspection"),
            )
        )
        return Response(
            {
                "asset": MediaAssetSerializer(asset).data,
                "upload": {
                    "url": presigned.url,
                    "method": presigned.method,
                    "headers": presigned.headers,
                    "storage_key": presigned.storage_key,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class MediaCompleteView(TenantAPIView):
    required_permission = "inspection.complete"

    def post(self, request, organization_id, asset_id):
        asset = complete_upload(asset_id=asset_id, organization_id=self.organization.id)
        return Response(MediaAssetSerializer(asset).data)


class MediaDetailView(TenantAPIView):
    required_permission = "inspection.view"

    def get(self, request, organization_id, asset_id):
        asset = MediaAsset.objects.filter(
            id=asset_id, organization=self.organization
        ).first()
        if asset is None:
            raise NotFound("Media asset not found.")
        return Response(MediaAssetSerializer(asset).data)

    def delete(self, request, organization_id, asset_id):
        if not self.membership.has_permission("inspection.complete"):
            raise PermissionDenied()
        deleted, _ = MediaAsset.objects.filter(
            id=asset_id, organization=self.organization
        ).delete()
        if not deleted:
            raise NotFound("Media asset not found.")
        return Response(status=status.HTTP_204_NO_CONTENT)
