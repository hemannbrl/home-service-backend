from shared.tenancy import TenantScopedViewSet

from ..selectors import search_properties
from .serializers import PropertySerializer


class PropertyViewSet(TenantScopedViewSet):
    serializer_class = PropertySerializer
    required_permissions = {
        "list": "customer.view",
        "retrieve": "customer.view",
        "create": "customer.manage",
        "update": "customer.manage",
        "partial_update": "customer.manage",
        "destroy": "customer.manage",
    }

    def get_queryset(self):
        qs = search_properties(
            organization=self.organization,
            query=self.request.query_params.get("q"),
        )
        customer = self.request.query_params.get("customer")
        if customer:
            qs = qs.filter(customer_id=customer)
        return qs
