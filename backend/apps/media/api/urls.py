from django.urls import path

from .views import MediaCompleteView, MediaDetailView, MediaListView

app_name = "media"

_p = "<uuid:organization_id>/media"

urlpatterns = [
    path(f"{_p}/", MediaListView.as_view(), name="list"),
    path(f"{_p}/<uuid:asset_id>/", MediaDetailView.as_view(), name="detail"),
    path(f"{_p}/<uuid:asset_id>/complete/", MediaCompleteView.as_view(), name="complete"),
]
