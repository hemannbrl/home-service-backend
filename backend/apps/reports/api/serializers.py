from rest_framework import serializers

from ..models import RepairRequestItem, Report, ReportComment


class RepairItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = RepairRequestItem
        fields = ["id", "finding_id", "title", "severity", "action", "note", "author_name", "created_at"]
        read_only_fields = ["id", "created_at"]


class ReportSerializer(serializers.ModelSerializer):
    pdf_url = serializers.SerializerMethodField()
    # Client activity from the public portal, surfaced to the inspector.
    receipt_confirmed_at = serializers.SerializerMethodField()
    comments = serializers.SerializerMethodField()
    repair_items = RepairItemSerializer(many=True, read_only=True)

    class Meta:
        model = Report
        fields = [
            "id",
            "inspection",
            "version",
            "status",
            "pdf_url",
            "receipt_confirmed_at",
            "comments",
            "repair_items",
            "generated_at",
            "published_at",
            "reviewed_at",
            "public_expires_at",
            "public_revoked",
            "created_at",
        ]
        read_only_fields = fields

    def get_receipt_confirmed_at(self, obj):
        log = obj.access_logs.filter(action="confirm_receipt").order_by("-created_at").first()
        return log.created_at if log else None

    def get_comments(self, obj):
        return ReportCommentSerializer(obj.comments.all(), many=True).data

    def get_pdf_url(self, obj):
        if not obj.pdf_storage_key:
            return None
        from shared.storage import get_storage

        return get_storage().generate_download_url(storage_key=obj.pdf_storage_key)


class PublicReportSerializer(serializers.ModelSerializer):
    """What a customer sees on the portal — snapshot data only, no internals."""

    pdf_url = serializers.SerializerMethodField()
    photos = serializers.SerializerMethodField()
    messages = serializers.SerializerMethodField()
    repair_items = RepairItemSerializer(many=True, read_only=True)

    class Meta:
        model = Report
        fields = ["version", "snapshot_data", "pdf_url", "photos", "messages", "repair_items", "published_at"]
        read_only_fields = fields

    def get_messages(self, obj):
        return ReportCommentSerializer(obj.comments.all(), many=True).data

    def get_pdf_url(self, obj):
        # HSI-2: return a proxy URL that re-checks revocation/expiry and logs access
        # on every download, instead of a raw long-lived signed object URL.
        if not obj.pdf_storage_key:
            return None
        request = self.context.get("request")
        token = self.context.get("token")
        if request is None or not token:
            return None
        return request.build_absolute_uri(f"/api/v1/public/reports/{token}/pdf/")

    def get_photos(self, obj):
        # HSI-33: expose report photos as revocation-aware proxy image URLs so the
        # portal can display them without leaking raw object URLs.
        request = self.context.get("request")
        token = self.context.get("token")
        if request is None or not token:
            return []
        photos = (obj.snapshot_data or {}).get("photos", [])
        return [
            {
                "id": p["id"],
                "filename": p.get("filename", ""),
                "url": request.build_absolute_uri(
                    f"/api/v1/public/reports/{token}/media/{p['id']}/"
                ),
            }
            for p in photos
        ]


class ReportCommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportComment
        fields = ["id", "author_name", "author_role", "body", "created_at"]
        read_only_fields = ["id", "author_role", "created_at"]
