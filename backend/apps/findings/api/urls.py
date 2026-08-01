from django.urls import path

from .views import FindingDetailView, FindingListView

app_name = "findings"

_p = "<uuid:organization_id>/inspections/<uuid:inspection_id>/findings"

urlpatterns = [
    path(f"{_p}/", FindingListView.as_view(), name="list"),
    path(f"{_p}/<uuid:finding_id>/", FindingDetailView.as_view(), name="detail"),
]
