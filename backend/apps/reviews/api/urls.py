from django.urls import path

from .views import RequestReviewView, ReviewsListView

app_name = "reviews"

urlpatterns = [
    path("<uuid:organization_id>/reviews/", ReviewsListView.as_view(), name="list"),
    path("<uuid:organization_id>/inspections/<uuid:inspection_id>/review-request/", RequestReviewView.as_view(), name="request"),
]
