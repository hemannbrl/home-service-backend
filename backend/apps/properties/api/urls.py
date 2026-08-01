from django.urls import path

from .views import PropertyViewSet

app_name = "properties"

_list = PropertyViewSet.as_view({"get": "list", "post": "create"})
_detail = PropertyViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)

urlpatterns = [
    path("<uuid:organization_id>/properties/", _list, name="property-list"),
    path("<uuid:organization_id>/properties/<uuid:pk>/", _detail, name="property-detail"),
]
