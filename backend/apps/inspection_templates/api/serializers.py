from rest_framework import serializers

from ..models import InspectionTemplate, TemplateVersion


class TemplateVersionSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = TemplateVersion
        fields = ["id", "version_number", "status", "published_at", "notes"]
        read_only_fields = fields


class TemplateVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TemplateVersion
        fields = [
            "id",
            "template",
            "version_number",
            "status",
            "schema",
            "notes",
            "published_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class InspectionTemplateSerializer(serializers.ModelSerializer):
    versions = TemplateVersionSummarySerializer(many=True, read_only=True)

    class Meta:
        model = InspectionTemplate
        fields = ["id", "name", "industry", "status", "versions", "created_at"]
        read_only_fields = ["id", "status", "versions", "created_at"]


class CreateTemplateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    industry = serializers.CharField(max_length=64, required=False, allow_blank=True)
    schema = serializers.JSONField(required=False)


class UpdateSchemaSerializer(serializers.Serializer):
    schema = serializers.JSONField()
