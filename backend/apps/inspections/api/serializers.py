from rest_framework import serializers

from apps.findings.api.serializers import FindingSerializer

from ..models import Inspection, InspectionResponse


class InspectionResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = InspectionResponse
        fields = [
            "id",
            "field_key",
            "value_type",
            "value_json",
            "severity",
            "recommendation",
            "display_order",
            "updated_at",
        ]
        read_only_fields = fields


class InspectionListSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    property_address = serializers.CharField(source="property.address_line1", read_only=True)
    # Client engagement on the latest published report, so the list can show a
    # receipt badge and a message button per row.
    receipt_confirmed = serializers.SerializerMethodField()
    message_count = serializers.SerializerMethodField()

    class Meta:
        model = Inspection
        fields = [
            "id",
            "reference",
            "status",
            "customer_name",
            "property_address",
            "assigned_to",
            "scheduled_at",
            "duration_minutes",
            "receipt_confirmed",
            "message_count",
            "created_at",
        ]
        read_only_fields = fields

    def _latest_report(self, obj):
        from apps.reports.models import ReportStatus

        return obj.reports.filter(status=ReportStatus.PUBLISHED).order_by("-version").first()

    def get_receipt_confirmed(self, obj):
        report = self._latest_report(obj)
        return bool(report and report.access_logs.filter(action="confirm_receipt").exists())

    def get_message_count(self, obj):
        report = self._latest_report(obj)
        return report.comments.count() if report else 0


class InspectionDetailSerializer(serializers.ModelSerializer):
    responses = InspectionResponseSerializer(many=True, read_only=True)
    findings = FindingSerializer(many=True, read_only=True)
    schema = serializers.JSONField(source="template_version.schema", read_only=True)

    class Meta:
        model = Inspection
        fields = [
            "id",
            "reference",
            "status",
            "property",
            "customer",
            "template_version",
            "schema",
            "assigned_to",
            "scheduled_at",
            "duration_minutes",
            "started_at",
            "completed_at",
            "reviewed_at",
            "published_at",
            "internal_notes",
            "responses",
            "findings",
            "created_at",
        ]
        read_only_fields = fields


class ScheduleInspectionSerializer(serializers.Serializer):
    scheduled_at = serializers.DateTimeField()
    duration_minutes = serializers.IntegerField(required=False, min_value=15, max_value=1440, default=60)
    assigned_to = serializers.UUIDField(required=False, allow_null=True)


class CreateInspectionSerializer(serializers.Serializer):
    property = serializers.UUIDField()
    template_version = serializers.UUIDField()
    customer = serializers.UUIDField(required=False)
    assigned_to = serializers.UUIDField(required=False, allow_null=True)
    scheduled_at = serializers.DateTimeField(required=False, allow_null=True)


class SaveResponseSerializer(serializers.Serializer):
    field_key = serializers.CharField(max_length=64)
    value = serializers.JSONField(required=False, allow_null=True)
    severity = serializers.CharField(required=False, allow_blank=True)
    recommendation = serializers.CharField(required=False, allow_blank=True)


class AssignInspectorSerializer(serializers.Serializer):
    assigned_to = serializers.UUIDField()
