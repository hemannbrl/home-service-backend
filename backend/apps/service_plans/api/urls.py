from django.urls import path

from .views import ServicePlansView

app_name = "service_plans"

urlpatterns = [
    path("<uuid:organization_id>/service-plans/", ServicePlansView.as_view(), name="list"),
]
