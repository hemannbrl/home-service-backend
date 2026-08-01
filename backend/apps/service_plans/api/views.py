from django.utils.dateparse import parse_datetime
from rest_framework.response import Response

from shared.tenancy import TenantAPIView

from ..models import ServicePlan


def _row(p: ServicePlan) -> dict:
    return {
        "id": str(p.id), "customer": str(p.customer_id),
        "property": str(p.property_id) if p.property_id else None,
        "template_version": str(p.template_version_id) if p.template_version_id else None,
        "cadence": p.cadence, "next_visit_at": p.next_visit_at, "active": p.active,
    }


class ServicePlansView(TenantAPIView):
    required_permissions = {"GET": "customer.view", "POST": "customer.manage", "DELETE": "customer.manage"}

    def get(self, request, organization_id):
        qs = ServicePlan.objects.filter(organization=self.organization)
        customer = request.query_params.get("customer")
        if customer:
            qs = qs.filter(customer_id=customer)
        return Response([_row(p) for p in qs])

    def post(self, request, organization_id):
        d = request.data
        plan = ServicePlan.objects.create(
            organization=self.organization,
            customer_id=d["customer"],
            property_id=d.get("property") or None,
            template_version_id=d.get("template_version") or None,
            cadence=d.get("cadence", ServicePlan.MONTHLY),
            next_visit_at=parse_datetime(d["next_visit_at"]) if isinstance(d.get("next_visit_at"), str) else d.get("next_visit_at"),
        )
        return Response(_row(plan), status=201)

    def delete(self, request, organization_id):
        ServicePlan.objects.filter(organization=self.organization, id=request.data.get("id")).update(active=False)
        return Response(status=204)
