from rest_framework import serializers

from ..models import CatalogItem, Quote, QuoteLineItem


class CatalogItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = CatalogItem
        fields = ["id", "name", "sku", "unit", "unit_price", "finding_category", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class QuoteLineItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuoteLineItem
        fields = [
            "id", "finding", "catalog_item", "description",
            "quantity", "unit_price", "line_total", "display_order",
        ]
        read_only_fields = ["id", "line_total"]


class QuoteSerializer(serializers.ModelSerializer):
    line_items = QuoteLineItemSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source="customer.name", read_only=True)

    class Meta:
        model = Quote
        fields = [
            "id", "number", "status", "customer", "customer_name", "inspection", "currency",
            "subtotal", "tax_rate", "tax_amount", "total", "notes",
            "valid_until", "approved_at", "line_items", "created_at",
        ]
        read_only_fields = [
            "id", "number", "status", "subtotal", "tax_amount", "total",
            "approved_at", "line_items", "created_at",
        ]


class CreateQuoteSerializer(serializers.Serializer):
    customer = serializers.UUIDField()
    inspection = serializers.UUIDField(required=False, allow_null=True)
    tax_rate = serializers.DecimalField(max_digits=5, decimal_places=4, required=False, default=0)
    notes = serializers.CharField(required=False, allow_blank=True)


class AddLineItemSerializer(serializers.Serializer):
    description = serializers.CharField(max_length=255, required=False, allow_blank=True)
    quantity = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, default=1)
    unit_price = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, default=0)
    finding = serializers.UUIDField(required=False, allow_null=True)
    catalog_item = serializers.UUIDField(required=False, allow_null=True)


class PublicQuoteSerializer(serializers.ModelSerializer):
    line_items = QuoteLineItemSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source="customer.name", read_only=True)

    class Meta:
        model = Quote
        fields = [
            "number", "status", "customer_name", "currency", "subtotal", "tax_amount", "total",
            "notes", "valid_until", "line_items",
        ]
        read_only_fields = fields
