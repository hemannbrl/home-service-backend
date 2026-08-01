from rest_framework import serializers

from ..models import Finding


class FindingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Finding
        fields = [
            "id",
            "inspection",
            "category",
            "title",
            "description",
            "severity",
            "status",
            "recommended_action",
            "estimated_urgency",
            "display_order",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "inspection", "created_at", "updated_at"]


class CreateFindingSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255)
    category = serializers.CharField(max_length=120, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    severity = serializers.ChoiceField(
        choices=Finding._meta.get_field("severity").choices, required=False, default="low"
    )
    recommended_action = serializers.CharField(required=False, allow_blank=True)
    estimated_urgency = serializers.ChoiceField(
        choices=Finding._meta.get_field("estimated_urgency").choices,
        required=False,
        default="routine",
    )
