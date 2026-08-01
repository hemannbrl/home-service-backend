from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from shared.tenancy import TenantAPIView

from ..models import Review
from ..services import request_review, resolve_review, review_summary, submit_review


class RequestReviewView(TenantAPIView):
    required_permission = "customer.manage"

    def post(self, request, organization_id, inspection_id):
        request_review(organization_id=self.organization.id, inspection_id=inspection_id)
        return Response({"requested": True}, status=201)


class ReviewsListView(TenantAPIView):
    required_permission = "customer.view"

    def get(self, request, organization_id):
        submitted = Review.objects.filter(organization=self.organization, submitted_at__isnull=False)
        return Response({
            "summary": review_summary(self.organization),
            "reviews": [
                {"id": str(r.id), "rating": r.rating, "body": r.body,
                 "author_name": r.author_name, "submitted_at": r.submitted_at}
                for r in submitted[:100]
            ],
        })


class _ReviewThrottle(AnonRateThrottle):
    scope = "public_report"


class PublicReviewView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [_ReviewThrottle]

    def get(self, request, token):
        r = resolve_review(token)
        return Response({"organization_name": r.organization.name, "submitted": r.is_submitted, "rating": r.rating})

    def post(self, request, token):
        r = submit_review(token=token, rating=request.data.get("rating", 0),
                          body=request.data.get("body", ""), author_name=request.data.get("author_name", ""))
        return Response({"submitted": True, "rating": r.rating}, status=201)
