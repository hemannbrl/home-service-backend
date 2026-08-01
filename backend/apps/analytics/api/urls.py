from django.urls import path

from .views import AnalyticsView

app_name = "analytics"

urlpatterns = [
    path("<uuid:organization_id>/analytics/", AnalyticsView.as_view(), name="analytics"),
]
