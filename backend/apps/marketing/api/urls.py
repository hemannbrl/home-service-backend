from django.urls import path

from .views import CampaignsView

app_name = "marketing"

urlpatterns = [
    path("<uuid:organization_id>/campaigns/", CampaignsView.as_view(), name="campaigns"),
]
