"""Intake request endpoints — inspector (create) and public (fill)."""
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from shared.tenancy import TenantAPIView

from ..models import IntakeRequest
from ..services.intake import (
    CreateIntakeCommand,
    SubmitIntakeCommand,
    create_intake_request,
    resolve_intake,
    submit_intake,
)


class IntakeRequestListView(TenantAPIView):
    required_permissions = {"GET": "customer.view", "POST": "customer.manage"}

    def get(self, request, organization_id):
        items = IntakeRequest.objects.filter(organization=self.organization)[:100]
        return Response([
            {"id": str(i.id), "recipient_email": i.recipient_email, "status": i.status,
             "customer": str(i.customer_id) if i.customer_id else None,
             "property": str(i.property_id) if i.property_id else None,
             "preferred_at": i.preferred_at, "created_at": i.created_at}
            for i in items
        ])

    def post(self, request, organization_id):
        intake = create_intake_request(
            CreateIntakeCommand(
                organization_id=self.organization.id,
                recipient_email=request.data.get("email", ""),
                message=request.data.get("message", ""),
            )
        )
        return Response({"id": str(intake.id), "status": intake.status}, status=status.HTTP_201_CREATED)


class _IntakeThrottle(AnonRateThrottle):
    scope = "public_report"


class PublicIntakeView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [_IntakeThrottle]

    def get(self, request, token):
        intake = resolve_intake(token)
        return Response({
            "organization_name": intake.organization.name,
            "message": intake.message,
        })


class PublicIntakeSubmitView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [_IntakeThrottle]

    def post(self, request, token):
        from django.utils.dateparse import parse_datetime

        d = request.data
        pref = d.get("preferred_at")
        submit_intake(
            SubmitIntakeCommand(
                token=token,
                name=d.get("name", ""),
                email=d.get("email", ""),
                phone=d.get("phone", ""),
                address_line1=d.get("address_line1", ""),
                city=d.get("city", ""),
                state=d.get("state", ""),
                postal_code=d.get("postal_code", ""),
                property_type=d.get("property_type", "single_family"),
                notes=d.get("notes", ""),
                preferred_at=parse_datetime(pref) if isinstance(pref, str) and pref else None,
            )
        )
        return Response({"detail": "Thanks — your details were submitted."}, status=status.HTTP_201_CREATED)
