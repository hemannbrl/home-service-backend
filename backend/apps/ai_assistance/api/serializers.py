from rest_framework import serializers

from ..models import AIRequest


class AIRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIRequest
        fields = [
            "id",
            "inspection",
            "kind",
            "model_name",
            "prompt_version",
            "output_json",
            "prompt_tokens",
            "completion_tokens",
            "accepted",
            "accepted_at",
            "created_at",
        ]
        read_only_fields = fields
