import json

from django.conf import settings
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from shared.tenancy import TenantAPIView

from ..models import Plan, Subscription
from ..services.entitlements import get_limits
from ..services.subscriptions import process_webhook_event, record_webhook
from .serializers import PlanSerializer, SubscriptionSerializer


class PlanListView(TenantAPIView):
    required_permission = "billing.manage"

    def get(self, request, organization_id):
        plans = Plan.objects.filter(is_active=True)
        return Response(PlanSerializer(plans, many=True).data)


class SubscriptionView(TenantAPIView):
    required_permission = "billing.manage"

    def get(self, request, organization_id):
        subscription = Subscription.objects.filter(organization=self.organization).first()
        limits = get_limits(self.organization)
        return Response(
            {
                "subscription": SubscriptionSerializer(subscription).data if subscription else None,
                "limits": {
                    "max_users": limits.max_users,
                    "max_inspections_per_month": limits.max_inspections_per_month,
                    "features": limits.features,
                },
            }
        )


class StripeWebhookView(APIView):
    """Inbound Stripe webhooks. Verifies the signature, then records + processes."""

    permission_classes = [AllowAny]
    authentication_classes: list = []

    def post(self, request):
        payload = request.body
        sig_header = request.META.get("HTTP_STRIPE_SIGNATURE", "")

        if settings.STRIPE_WEBHOOK_SECRET:
            import stripe

            try:
                event = stripe.Webhook.construct_event(
                    payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
                )
                event = event.to_dict() if hasattr(event, "to_dict") else dict(event)
            except Exception:  # noqa: BLE001 - invalid signature or payload
                return Response(status=status.HTTP_400_BAD_REQUEST)
        elif settings.DEBUG:
            # Only in DEBUG (dev/test), with no secret configured, accept raw JSON so
            # the flow can be exercised without Stripe. HSI-3: never do this in prod.
            try:
                event = json.loads(payload or b"{}")
            except json.JSONDecodeError:
                return Response(status=status.HTTP_400_BAD_REQUEST)
        else:
            # HSI-3: fail closed — a missing webhook secret in production must not
            # allow unsigned payloads to be trusted.
            return Response(
                {"detail": "Webhook secret not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        event_id = event.get("id")
        if not event_id:
            return Response(status=status.HTTP_400_BAD_REQUEST)

        record, _created = record_webhook(
            stripe_event_id=event_id,
            event_type=event.get("type", ""),
            payload=event,
        )
        process_webhook_event(record)
        return Response(status=status.HTTP_200_OK)
