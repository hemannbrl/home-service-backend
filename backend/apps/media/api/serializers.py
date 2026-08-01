from rest_framework import serializers

from ..models import MediaAsset


class MediaAssetSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()
    thumbnail_url = serializers.SerializerMethodField()

    class Meta:
        model = MediaAsset
        fields = [
            "id",
            "inspection",
            "media_type",
            "original_filename",
            "content_type",
            "size_bytes",
            "width",
            "height",
            "processing_status",
            "processing_error",
            "download_url",
            "thumbnail_url",
            "created_at",
        ]
        read_only_fields = fields

    def _url(self, key):
        if not key:
            return None
        from shared.storage import get_storage

        return get_storage().generate_download_url(storage_key=key)

    def get_download_url(self, obj):
        return self._url(obj.storage_key) if obj.is_ready else None

    def get_thumbnail_url(self, obj):
        return self._url(obj.thumbnail_key)


class RequestUploadSerializer(serializers.Serializer):
    filename = serializers.CharField(max_length=255)
    content_type = serializers.CharField(max_length=100)
    size_bytes = serializers.IntegerField(min_value=1)
    inspection = serializers.UUIDField(required=False, allow_null=True)
