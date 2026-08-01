from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from apps.audit.services import record_audit
from shared.exceptions import ValidationError

from ..services.public_approval import resolve_public_quote, respond_to_quote
from .serializers import PublicQuoteSerializer


class PublicQuoteThrottle(AnonRateThrottle):
    scope = "public_report"


class PublicQuoteView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [PublicQuoteThrottle]

    def get(self, request, token):
        quote = resolve_public_quote(token)
        return Response(PublicQuoteSerializer(quote).data)


class PublicQuoteRespondView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [PublicQuoteThrottle]

    def post(self, request, token):
        approve = bool(request.data.get("approve", False))
        # HSI-6: require an explicit acknowledgment so a stray click / link preview
        # cannot bind the customer to an approval.
        if not request.data.get("acknowledged"):
            raise ValidationError("You must acknowledge before responding to the quote.")

        quote = respond_to_quote(token=token, approve=approve)

        # HSI-6: record who responded (IP/UA) for a forensic trail.
        record_audit(
            action="quote.approved" if approve else "quote.declined",
            organization_id=quote.organization_id,
            object_type="quote",
            object_id=quote.id,
            metadata={"number": quote.number},
            request=request,
        )
        return Response({"status": quote.status})
