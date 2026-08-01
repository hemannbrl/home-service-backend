from rest_framework import serializers
from rest_framework.response import Response

from shared.tenancy import TenantAPIView

from .models import AuditEvent


class AuditEventSerializer(serializers.ModelSerializer):
    actor_email = serializers.EmailField(source="actor.email", read_only=True, default=None)

    class Meta:
        model = AuditEvent
        fields = [
            "id", "action", "actor_email", "object_type", "object_id",
            "metadata", "request_id", "ip_address", "created_at",
        ]
        read_only_fields = fields


class AuditEventListView(TenantAPIView):
    required_permission = "organization.manage"

    def get(self, request, organization_id):
        events = AuditEvent.objects.filter(organization=self.organization).select_related("actor")
        action = request.query_params.get("action")
        if action:
            events = events.filter(action=action)
        return Response(AuditEventSerializer(events[:200], many=True).data)
