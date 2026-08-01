from rest_framework import serializers

from ..models import Plan, Subscription


class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = ["code", "name", "price", "interval", "max_users",
                  "max_inspections_per_month", "features"]
        read_only_fields = fields


class SubscriptionSerializer(serializers.ModelSerializer):
    plan_code = serializers.SlugField(source="plan.code", read_only=True)
    plan_name = serializers.CharField(source="plan.name", read_only=True)

    class Meta:
        model = Subscription
        fields = ["id", "plan_code", "plan_name", "status", "current_period_end", "created_at"]
        read_only_fields = fields
