from rest_framework.response import Response

from shared.tenancy import TenantAPIView

from ..models import Campaign
from ..services import run_campaign


class CampaignsView(TenantAPIView):
    required_permissions = {"GET": "customer.view", "POST": "customer.manage"}

    def get(self, request, organization_id):
        return Response([
            {"id": str(c.id), "segment": c.segment, "subject": c.subject,
             "recipient_count": c.recipient_count, "created_at": c.created_at}
            for c in Campaign.objects.filter(organization=self.organization)[:100]
        ])

    def post(self, request, organization_id):
        d = request.data
        subject = (d.get("subject") or "").strip()
        body = (d.get("body") or "").strip()
        if not subject or not body:
            return Response({"detail": "Subject and body are required."}, status=400)
        campaign = run_campaign(
            organization_id=self.organization.id, organization=self.organization,
            segment=d.get("segment", Campaign.ALL), subject=subject, body=body,
        )
        return Response({"id": str(campaign.id), "recipient_count": campaign.recipient_count}, status=201)
