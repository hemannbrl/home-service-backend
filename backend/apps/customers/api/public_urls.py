from django.urls import path

from .intake_views import PublicIntakeSubmitView, PublicIntakeView

app_name = "public_intake"

urlpatterns = [
    path("intake/<str:token>/", PublicIntakeView.as_view(), name="detail"),
    path("intake/<str:token>/submit/", PublicIntakeSubmitView.as_view(), name="submit"),
]
