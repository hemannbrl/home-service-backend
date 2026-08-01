from django.urls import path

from .views import PlanListView, SubscriptionView

app_name = "billing"

urlpatterns = [
    path("<uuid:organization_id>/billing/plans/", PlanListView.as_view(), name="plans"),
    path("<uuid:organization_id>/billing/subscription/", SubscriptionView.as_view(), name="subscription"),
]
