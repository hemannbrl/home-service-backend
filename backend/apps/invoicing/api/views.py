from rest_framework.response import Response

from shared.tenancy import TenantAPIView

from ..models import Invoice
from ..services import create_checkout, create_invoice_from_quote


def _row(i: Invoice) -> dict:
    return {
        "id": str(i.id), "number": i.number, "amount": str(i.amount), "currency": i.currency,
        "status": i.status, "checkout_url": i.checkout_url,
        "quote": str(i.quote_id) if i.quote_id else None,
        "customer": str(i.customer_id) if i.customer_id else None,
        "paid_at": i.paid_at, "created_at": i.created_at,
    }


class InvoicesView(TenantAPIView):
    required_permissions = {"GET": "customer.view", "POST": "customer.manage"}

    def get(self, request, organization_id):
        qs = Invoice.objects.filter(organization=self.organization)
        customer = request.query_params.get("customer")
        if customer:
            qs = qs.filter(customer_id=customer)
        return Response([_row(i) for i in qs[:200]])

    def post(self, request, organization_id):
        """Create an invoice from a quote and start a Stripe Checkout session."""
        invoice = create_invoice_from_quote(
            organization_id=self.organization.id, quote_id=request.data["quote"]
        )
        create_checkout(invoice=invoice)
        return Response(_row(invoice), status=201)
