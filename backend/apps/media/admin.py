from django.contrib import admin

from .models import MediaAsset


@admin.register(MediaAsset)
class MediaAssetAdmin(admin.ModelAdmin):
    list_display = ["original_filename", "organization", "media_type", "processing_status", "created_at"]
    list_filter = ["organization", "media_type", "processing_status"]
    search_fields = ["original_filename", "storage_key"]
    raw_id_fields = ["inspection", "uploaded_by"]
    readonly_fields = ["checksum", "width", "height", "size_bytes"]
