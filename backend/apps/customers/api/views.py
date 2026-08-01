from shared.tenancy import TenantScopedViewSet

from ..selectors import search_customers
from .serializers import CustomerSerializer


class CustomerViewSet(TenantScopedViewSet):
    serializer_class = CustomerSerializer
    required_permissions = {
        "list": "customer.view",
        "retrieve": "customer.view",
        "create": "customer.manage",
        "update": "customer.manage",
        "partial_update": "customer.manage",
        "destroy": "customer.manage",
    }

    def get_queryset(self):
        return search_customers(
            organization=self.organization,
            query=self.request.query_params.get("q"),
        )
