"""Public agreement view + e-signature (no account)."""
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from ..services.agreement import resolve_agreement, sign_agreement


class _AgreementThrottle(AnonRateThrottle):
    scope = "public_report"


def _client_ip(request):
    fwd = request.META.get("HTTP_X_FORWARDED_FOR")
    return fwd.split(",")[0].strip() if fwd else request.META.get("REMOTE_ADDR")


class PublicAgreementView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [_AgreementThrottle]

    def get(self, request, token):
        a = resolve_agreement(token)
        return Response({
            "organization_name": a.organization.name,
            "body": a.body,
            "signed": a.is_signed,
            "signer_name": a.signer_name,
            "signed_at": a.signed_at,
        })

    def post(self, request, token):
        a = sign_agreement(token=token, name=request.data.get("name", ""), ip=_client_ip(request))
        return Response({"signed": True, "signer_name": a.signer_name, "signed_at": a.signed_at},
                        status=status.HTTP_201_CREATED)
