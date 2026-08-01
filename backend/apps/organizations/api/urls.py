from django.urls import path

from .views import MembershipViewSet, OrganizationViewSet, RoleViewSet

app_name = "organizations"

organization_list = OrganizationViewSet.as_view({"get": "list", "post": "create"})
organization_detail = OrganizationViewSet.as_view({"get": "retrieve", "delete": "destroy"})
member_list = MembershipViewSet.as_view({"get": "list", "post": "create"})
member_detail = MembershipViewSet.as_view({"get": "retrieve"})
role_list = RoleViewSet.as_view({"get": "list"})
role_detail = RoleViewSet.as_view({"get": "retrieve"})

urlpatterns = [
    path("", organization_list, name="organization-list"),
    path("<uuid:organization_id>/", organization_detail, name="organization-detail"),
    path("<uuid:organization_id>/members/", member_list, name="member-list"),
    path("<uuid:organization_id>/members/<uuid:pk>/", member_detail, name="member-detail"),
    path("<uuid:organization_id>/roles/", role_list, name="role-list"),
    path("<uuid:organization_id>/roles/<uuid:pk>/", role_detail, name="role-detail"),
]
