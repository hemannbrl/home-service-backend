from django.urls import path

from .views import NotificationListView

app_name = "notifications"

urlpatterns = [
    path(
        "<uuid:organization_id>/notifications/",
        NotificationListView.as_view(),
        name="notification-list",
    ),
]
