"""Tenant resolution and enforcement for the API layer.

The active tenant is resolved from the ``organization_id`` in the URL and then
validated against the authenticated user's membership. Membership — never the URL
value alone — is the authority. If the user has no active membership we raise 404
so the API never confirms the existence of another tenant's organization.

Every tenant-scoped endpoint inherits ``TenantScopedViewSet``, which:
  * resolves and attaches ``request.organization`` and ``request.membership``,
  * enforces per-action permission codes,
  * filters querysets to the active organization by default.
"""
from __future__ import annotations

from rest_framework import permissions, views, viewsets
from rest_framework.exceptions import NotFound, PermissionDenied

from apps.organizations.selectors import get_active_membership


class IsOrganizationMember(permissions.BasePermission):
    """Passes only when the request has a resolved active membership."""

    def has_permission(self, request, view):
        return getattr(request, "membership", None) is not None


class TenantScopedMixin:
    """Tenant resolution + per-action permission enforcement for a GenericViewSet.

    Compose this with the DRF action mixins a resource actually needs, e.g.::

        class RoleViewSet(TenantScopedMixin, ListModelMixin, GenericViewSet): ...

    Subclasses set ``required_permissions`` mapping DRF actions to permission
    codes, e.g. ``{"create": "inspection.create", "*": "inspection.view"}``.
    """

    permission_classes = [IsOrganizationMember]
    organization_url_kwarg = "organization_id"
    required_permissions: dict[str, str] = {}

    def initial(self, request, *args, **kwargs):
        # Runs after authentication so request.user reflects DRF auth.
        organization_id = self.kwargs.get(self.organization_url_kwarg)
        membership = get_active_membership(
            user=request.user, organization_id=organization_id
        )
        if membership is None:
            # Do not distinguish "no such org" from "not a member".
            raise NotFound("Organization not found.")

        request.organization = membership.organization
        request.membership = membership
        self.organization = membership.organization
        self.membership = membership

        super().initial(request, *args, **kwargs)
        self._check_action_permission()

    def _check_action_permission(self):
        code = self.required_permissions.get(
            self.action, self.required_permissions.get("*")
        )
        if code and not self.membership.has_permission(code):
            raise PermissionDenied("You do not have permission to perform this action.")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["organization"] = getattr(self, "organization", None)
        context["membership"] = getattr(self, "membership", None)
        return context

    def get_queryset(self):
        qs = super().get_queryset()
        # Defence in depth: always scope to the active organization.
        return qs.filter(organization=self.organization)

    def perform_create(self, serializer):
        serializer.save(organization=self.organization)


class TenantScopedViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    """Full-CRUD tenant-scoped viewset for the common case."""


def resolve_membership_or_404(request, organization_id):
    membership = get_active_membership(user=request.user, organization_id=organization_id)
    if membership is None:
        raise NotFound("Organization not found.")
    return membership


class TenantAPIView(views.APIView):
    """Base APIView for custom tenant-scoped endpoints (non-CRUD actions).

    Resolves and attaches ``self.organization``/``self.membership`` from the URL
    and enforces an optional ``required_permission`` code.
    """

    permission_classes = [IsOrganizationMember]
    organization_url_kwarg = "organization_id"
    required_permission: str | None = None
    # HSI-36: declarative per-HTTP-method permission map, e.g.
    #   required_permissions = {"GET": "report.view_all", "POST": "inspection.publish"}
    # A "*" key applies to any method not listed. Checked in addition to
    # `required_permission` (which still applies to every method).
    required_permissions: dict[str, str] = {}

    def initial(self, request, *args, **kwargs):
        organization_id = self.kwargs.get(self.organization_url_kwarg)
        membership = resolve_membership_or_404(request, organization_id)
        request.organization = membership.organization
        request.membership = membership
        self.organization = membership.organization
        self.membership = membership

        super().initial(request, *args, **kwargs)

        codes = []
        if self.required_permission:
            codes.append(self.required_permission)
        method_code = self.required_permissions.get(
            request.method, self.required_permissions.get("*")
        )
        if method_code:
            codes.append(method_code)
        for code in codes:
            if not membership.has_permission(code):
                raise PermissionDenied("You do not have permission to perform this action.")

    def paginated(self, queryset, serializer_class):
        """HSI-16: paginate a list response with the configured pagination class.

        Plain APIViews don't invoke DRF pagination automatically; this wraps a
        queryset in the standard ``{count, next, previous, results}`` envelope.
        """
        from rest_framework.settings import api_settings

        paginator = api_settings.DEFAULT_PAGINATION_CLASS()
        page = paginator.paginate_queryset(queryset, self.request, view=self)
        data = serializer_class(page, many=True, context={"request": self.request}).data
        return paginator.get_paginated_response(data)

