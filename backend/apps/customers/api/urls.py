from django.urls import path

from .intake_views import IntakeRequestListView
from .views import CustomerViewSet

app_name = "customers"

_list = CustomerViewSet.as_view({"get": "list", "post": "create"})
_detail = CustomerViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)

urlpatterns = [
    path("<uuid:organization_id>/customers/", _list, name="customer-list"),
    path("<uuid:organization_id>/customers/<uuid:pk>/", _detail, name="customer-detail"),
    path("<uuid:organization_id>/intake-requests/", IntakeRequestListView.as_view(), name="intake-list"),
]
