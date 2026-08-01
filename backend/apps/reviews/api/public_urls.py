from django.urls import path

from .views import PublicReviewView

app_name = "public_reviews"

urlpatterns = [
    path("reviews/<str:token>/", PublicReviewView.as_view(), name="review"),
]
