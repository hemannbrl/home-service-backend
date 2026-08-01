from django.urls import path

from .api import AuditEventListView

app_name = "audit"

urlpatterns = [
    path("<uuid:organization_id>/audit-events/", AuditEventListView.as_view(), name="list"),
]
