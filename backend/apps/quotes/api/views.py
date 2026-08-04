from rest_framework import status
from rest_framework.response import Response

from shared.exceptions import NotFound, ValidationError
from shared.tenancy import TenantAPIView, TenantScopedViewSet

from ..models import CatalogItem, Quote
from ..services.manage_quote import (
    AddLineItemCommand,
    CreateQuoteCommand,
    add_line_item,
    create_quote,
    remove_line_item,
    send_quote,
    set_quote_tax_rate,
)
from .serializers import (
    AddLineItemSerializer,
    CatalogItemSerializer,
    CreateQuoteSerializer,
    QuoteLineItemSerializer,
    QuoteSerializer,
)


class CatalogItemViewSet(TenantScopedViewSet):
    serializer_class = CatalogItemSerializer
    queryset = CatalogItem.objects.all()
    required_permissions = {
        "list": "customer.view",
        "retrieve": "customer.view",
        "create": "quote.manage",
        "update": "quote.manage",
        "partial_update": "quote.manage",
        "destroy": "quote.manage",
    }


class QuoteListView(TenantAPIView):
    required_permissions = {"GET": "customer.view", "POST": "quote.manage"}

    def get(self, request, organization_id):
        quotes = Quote.objects.filter(organization=self.organization).prefetch_related("line_items")
        customer = request.query_params.get("customer")
        if customer:
            quotes = quotes.filter(customer_id=customer)
        inspection = request.query_params.get("inspection")
        if inspection:
            quotes = quotes.filter(inspection_id=inspection)
        return self.paginated(quotes, QuoteSerializer)

    def post(self, request, organization_id):
        serializer = CreateQuoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        quote = create_quote(
            CreateQuoteCommand(
                organization_id=self.organization.id,
                customer_id=data["customer"],
                inspection_id=data.get("inspection"),
                tax_rate=data.get("tax_rate", 0),
                notes=data.get("notes", ""),
            )
        )
        return Response(QuoteSerializer(quote).data, status=status.HTTP_201_CREATED)


class QuoteDetailView(TenantAPIView):
    required_permissions = {"GET": "customer.view", "PATCH": "quote.manage"}

    def get(self, request, organization_id, quote_id):
        quote = Quote.objects.filter(
            id=quote_id, organization=self.organization
        ).prefetch_related("line_items").first()
        if quote is None:
            raise NotFound("Quote not found.")
        return Response(QuoteSerializer(quote).data)

    def patch(self, request, organization_id, quote_id):
        # Currently the only editable quote field is the tax rate (draft only).
        from decimal import Decimal, InvalidOperation

        try:
            tax_rate = Decimal(str(request.data.get("tax_rate", "0")))
        except (InvalidOperation, TypeError) as exc:
            raise ValidationError("Invalid tax rate.") from exc
        quote = set_quote_tax_rate(
            organization_id=self.organization.id, quote_id=quote_id, tax_rate=tax_rate
        )
        return Response(QuoteSerializer(quote).data)


class QuoteLineItemsView(TenantAPIView):
    required_permission = "quote.manage"

    def post(self, request, organization_id, quote_id):
        serializer = AddLineItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        item = add_line_item(
            AddLineItemCommand(
                organization_id=self.organization.id,
                quote_id=quote_id,
                description=data.get("description", ""),
                quantity=data.get("quantity", 1),
                unit_price=data.get("unit_price", 0),
                finding_id=data.get("finding"),
                catalog_item_id=data.get("catalog_item"),
            )
        )
        return Response(QuoteLineItemSerializer(item).data, status=status.HTTP_201_CREATED)


class QuoteLineItemDetailView(TenantAPIView):
    required_permission = "quote.manage"

    def delete(self, request, organization_id, quote_id, line_item_id):
        quote = remove_line_item(
            organization_id=self.organization.id, quote_id=quote_id, line_item_id=line_item_id
        )
        return Response(QuoteSerializer(quote).data)


class QuoteSendView(TenantAPIView):
    required_permission = "quote.manage"

    def post(self, request, organization_id, quote_id):
        quote, token = send_quote(
            organization_id=self.organization.id, quote_id=quote_id
        )
        from django.conf import settings

        data = QuoteSerializer(quote).data
        data["public_url"] = f"{settings.PUBLIC_REPORT_BASE_URL.replace('/reports/public', '/quotes/public')}/{token}/"
        return Response(data)
