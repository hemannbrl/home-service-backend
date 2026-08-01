"""Activity / message log endpoints.

Surfaces the Notification rows (every outbound email the system produced) plus a
snapshot of the outbox so the team — and, in development, the developer — can see
exactly what was sent, to whom, and with which link. In dev the email backend only
prints to the server console, so this is the one place the whole flow is visible.
"""
from rest_framework.response import Response

from shared.tenancy import TenantAPIView

from ..models import Notification, OutboxEvent


class NotificationListView(TenantAPIView):
    """Recent outbound messages for the org, newest first."""

    required_permissions = {"GET": "customer.view"}

    def get(self, request, organization_id):
        items = Notification.objects.filter(organization=self.organization).order_by(
            "-created_at"
        )[:100]
        pending = OutboxEvent.objects.filter(
            organization=self.organization, status="pending"
        ).count()
        return Response(
            {
                "pending_events": pending,
                "results": [
                    {
                        "id": str(n.id),
                        "recipient_email": n.recipient_email,
                        "subject": n.subject,
                        "body": n.body,
                        "status": n.status,
                        "error": n.error,
                        "sent_at": n.sent_at,
                        "created_at": n.created_at,
                    }
                    for n in items
                ],
            }
        )
