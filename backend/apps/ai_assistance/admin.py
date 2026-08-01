from django.contrib import admin

from .models import AIRequest


@admin.register(AIRequest)
class AIRequestAdmin(admin.ModelAdmin):
    list_display = ["kind", "organization", "model_name", "accepted", "created_at"]
    list_filter = ["organization", "kind", "accepted"]
    readonly_fields = [
        "organization", "inspection", "requested_by", "kind", "model_name",
        "prompt_version", "input_hash", "output_json", "prompt_tokens",
        "completion_tokens", "accepted", "accepted_by", "accepted_at",
    ]
