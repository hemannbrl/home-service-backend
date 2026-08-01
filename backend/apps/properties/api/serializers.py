from rest_framework import serializers

from apps.customers.models import Customer

from ..models import Property


class PropertySerializer(serializers.ModelSerializer):
    customer = serializers.PrimaryKeyRelatedField(queryset=Customer.objects.none())
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    full_address = serializers.CharField(read_only=True)

    class Meta:
        model = Property
        fields = [
            "id",
            "customer",
            "customer_name",
            "address_line1",
            "address_line2",
            "city",
            "state",
            "postal_code",
            "country",
            "property_type",
            "year_built",
            "metadata",
            "full_address",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "customer_name", "full_address", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Scope the customer choices to the active organization so a property can
        # never be attached to another tenant's customer.
        organization = self.context.get("organization")
        if organization is not None:
            self.fields["customer"].queryset = Customer.objects.filter(
                organization=organization
            )
