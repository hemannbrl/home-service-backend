from rest_framework import mixins, status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from shared.tenancy import TenantScopedMixin

from ..models import Membership, Organization, Role
from ..selectors import get_active_membership
from ..services.create_organization import (
    CreateOrganizationCommand,
    create_organization,
)
from ..services.delete_organization import delete_organization
from ..services.invite_member import InviteMemberCommand, invite_member
from .serializers import (
    CreateOrganizationSerializer,
    InviteMemberSerializer,
    MembershipSerializer,
    OrganizationSerializer,
    RoleSerializer,
)


class OrganizationViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """Entry-point resource: a user's own organizations.

    Not tenant-scoped — this is how a user discovers which tenants they belong to.
    Retrieve/list are constrained to organizations the user is an active member of.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = OrganizationSerializer
    lookup_field = "id"
    lookup_url_kwarg = "organization_id"

    def get_queryset(self):
        return Organization.objects.filter(
            memberships__user=self.request.user, memberships__status="active"
        ).distinct()

    def create(self, request, *args, **kwargs):
        serializer = CreateOrganizationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        organization = create_organization(
            CreateOrganizationCommand(
                name=serializer.validated_data["name"],
                trade_type=serializer.validated_data["trade_type"],
                owner_id=request.user.id,
            )
        )
        return Response(
            OrganizationSerializer(organization).data, status=status.HTTP_201_CREATED
        )

    def destroy(self, request, *args, **kwargs):
        organization = self.get_object()  # scoped to the user's active orgs
        from shared.exceptions import PermissionDenied

        membership = get_active_membership(user=request.user, organization_id=organization.id)
        if membership is None or not membership.has_permission("organization.manage"):
            raise PermissionDenied("You do not have permission to delete this organization.")
        delete_organization(organization_id=organization.id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class RoleViewSet(
    TenantScopedMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = RoleSerializer
    queryset = Role.objects.all()
    # HSI-10: reading roles/members uses member.view (broader), not member.invite.
    required_permissions = {"*": "member.view"}


class MembershipViewSet(
    TenantScopedMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = MembershipSerializer
    queryset = Membership.objects.select_related("user", "role").all()
    # HSI-10: read with member.view; creating an invite needs member.invite.
    required_permissions = {
        "list": "member.view",
        "retrieve": "member.view",
        "create": "member.invite",
    }

    def create(self, request, *args, **kwargs):
        # initial() has already resolved membership and checked member.invite.
        serializer = InviteMemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        membership = invite_member(
            InviteMemberCommand(
                organization_id=self.organization.id,
                invited_by_id=request.user.id,
                email=serializer.validated_data["email"],
                role_slug=serializer.validated_data["role_slug"],
            )
        )
        return Response(
            MembershipSerializer(membership).data, status=status.HTTP_201_CREATED
        )
