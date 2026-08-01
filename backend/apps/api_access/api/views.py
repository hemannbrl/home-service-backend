"""GROW-4: token/webhook management (staff) + the token-authenticated public API."""
import secrets

from rest_framework.response import Response
from rest_framework.views import APIView

from shared.tenancy import TenantAPIView

from ..auth import ApiTokenAuthentication, HasApiToken
from ..models import ApiToken, Webhook
from ..services import issue_api_token

# ---- Management (staff, session-authenticated, org-scoped) ----------------

class ApiTokensView(TenantAPIView):
    required_permissions = {"GET": "organization.manage", "POST": "organization.manage", "DELETE": "organization.manage"}

    def get(self, request, organization_id):
        return Response([
            {"id": str(t.id), "name": t.name, "prefix": t.prefix, "revoked": t.revoked,
             "last_used_at": t.last_used_at, "created_at": t.created_at}
            for t in ApiToken.objects.filter(organization=self.organization)
        ])

    def post(self, request, organization_id):
        token, raw = issue_api_token(organization_id=self.organization.id, name=request.data.get("name", "API token"))
        # The raw token is returned exactly once.
        return Response({"id": str(token.id), "name": token.name, "token": raw}, status=201)

    def delete(self, request, organization_id):
        ApiToken.objects.filter(organization=self.organization, id=request.data.get("id")).update(revoked=True)
        return Response(status=204)


class WebhooksView(TenantAPIView):
    required_permissions = {"GET": "organization.manage", "POST": "organization.manage", "DELETE": "organization.manage"}

    def get(self, request, organization_id):
        return Response([
            {"id": str(w.id), "url": w.url, "event_types": w.event_types, "active": w.active, "created_at": w.created_at}
            for w in Webhook.objects.filter(organization=self.organization)
        ])

    def post(self, request, organization_id):
        w = Webhook.objects.create(
            organization=self.organization,
            url=request.data.get("url", ""),
            secret=secrets.token_urlsafe(24),
            event_types=request.data.get("event_types", []),
        )
        return Response({"id": str(w.id), "url": w.url, "secret": w.secret, "event_types": w.event_types}, status=201)

    def delete(self, request, organization_id):
        Webhook.objects.filter(organization=self.organization, id=request.data.get("id")).delete()
        return Response(status=204)


# ---- Public API (Bearer-token authenticated, scoped to the token's org) ----

class _ExtView(APIView):
    authentication_classes = [ApiTokenAuthentication]
    permission_classes = [HasApiToken]

    @property
    def org_id(self):
        return self.request.auth.organization_id


class ExtInspectionsView(_ExtView):
    def get(self, request):
        from apps.inspections.models import Inspection

        rows = Inspection.objects.filter(organization_id=self.org_id).select_related("customer", "property")[:200]
        return Response([
            {"id": str(i.id), "reference": i.reference, "status": i.status,
             "customer": getattr(i.customer, "name", ""), "address": getattr(i.property, "address_line1", ""),
             "scheduled_at": i.scheduled_at, "created_at": i.created_at}
            for i in rows
        ])


class ExtCustomersView(_ExtView):
    def get(self, request):
        from apps.customers.models import Customer

        rows = Customer.objects.filter(organization_id=self.org_id)[:500]
        return Response([
            {"id": str(c.id), "name": c.name, "email": c.email, "phone": c.phone, "created_at": c.created_at}
            for c in rows
        ])
