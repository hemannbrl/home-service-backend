from rest_framework import serializers

from ..models import Membership, Organization, Role


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = [
            "id",
            "name",
            "slug",
            "trade_type",
            "timezone",
            "default_currency",
            "subscription_status",
            "branding_settings",
            "report_settings",
            "created_at",
        ]
        read_only_fields = ["id", "slug", "subscription_status", "created_at"]


class CreateOrganizationSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    trade_type = serializers.ChoiceField(
        choices=Organization._meta.get_field("trade_type").choices,
        required=False,
        default="other",
    )


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ["id", "slug", "name", "permissions", "is_system"]
        read_only_fields = fields


class MembershipSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    user_id = serializers.UUIDField(source="user.id", read_only=True)
    user_name = serializers.CharField(source="user.full_name", read_only=True)
    role_slug = serializers.SlugField(source="role.slug", read_only=True)
    role_name = serializers.CharField(source="role.name", read_only=True)

    class Meta:
        model = Membership
        fields = [
            "id",
            "user_id",
            "user_email",
            "user_name",
            "role_slug",
            "role_name",
            "status",
            "joined_at",
            "created_at",
        ]
        read_only_fields = fields


class InviteMemberSerializer(serializers.Serializer):
    email = serializers.EmailField()
    role_slug = serializers.SlugField()
