from rest_framework import status
from rest_framework.response import Response

from shared.exceptions import NotFound, PermissionDenied
from shared.tenancy import TenantAPIView

from ..selectors import get_inspection, list_inspections
from ..services.assign_inspector import AssignInspectorCommand, assign_inspector
from ..services.create_inspection import CreateInspectionCommand, create_inspection
from ..services.save_response import SaveResponseCommand, save_response
from ..services.schedule import ScheduleCommand, schedule_inspection
from ..services.transitions import (
    InspectionActionCommand,
    approve_inspection,
    cancel_inspection,
    publish_inspection,
    reopen_for_edits,
    send_to_client,
    start_review,
    submit_inspection,
)
from .serializers import (
    AssignInspectorSerializer,
    CreateInspectionSerializer,
    InspectionDetailSerializer,
    InspectionListSerializer,
    InspectionResponseSerializer,
    SaveResponseSerializer,
    ScheduleInspectionSerializer,
)


def _require(membership, code):
    if not membership.has_permission(code):
        raise PermissionDenied()


class InspectionListView(TenantAPIView):
    def get(self, request, organization_id):
        _require(self.membership, "inspection.view")
        from django.utils.dateparse import parse_datetime

        def _dt(name):
            # A '+' in an un-encoded query string decodes to a space; tolerate both.
            raw = request.query_params.get(name)
            return parse_datetime(raw.replace(" ", "+")) if raw else None

        mine = request.query_params.get("mine") == "true"
        scheduled_from, scheduled_to = _dt("scheduled_from"), _dt("scheduled_to")
        inspections = list_inspections(
            organization=self.organization,
            status=request.query_params.get("status"),
            assigned_to_id=request.user.id if mine else None,
            customer_id=request.query_params.get("customer"),
            scheduled_from=scheduled_from,
            scheduled_to=scheduled_to,
            order="scheduled_at" if (scheduled_from or scheduled_to) else None,
        )
        return self.paginated(inspections, InspectionListSerializer)

    def post(self, request, organization_id):
        _require(self.membership, "inspection.create")
        serializer = CreateInspectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        inspection = create_inspection(
            CreateInspectionCommand(
                organization_id=self.organization.id,
                property_id=data["property"],
                template_version_id=data["template_version"],
                customer_id=data.get("customer"),
                assigned_to_id=data.get("assigned_to"),
                scheduled_at=data.get("scheduled_at"),
            )
        )
        return Response(
            InspectionDetailSerializer(inspection).data, status=status.HTTP_201_CREATED
        )


class InspectionScheduleView(TenantAPIView):
    required_permission = "inspection.create"

    def post(self, request, organization_id, inspection_id):
        serializer = ScheduleInspectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        inspection = schedule_inspection(
            ScheduleCommand(
                organization_id=self.organization.id,
                inspection_id=inspection_id,
                scheduled_at=data["scheduled_at"],
                duration_minutes=data.get("duration_minutes") or 60,
                assigned_to_id=data.get("assigned_to"),
            )
        )
        return Response(InspectionDetailSerializer(inspection).data)


class InspectionDetailView(TenantAPIView):
    required_permission = "inspection.view"

    def get(self, request, organization_id, inspection_id):
        inspection = get_inspection(organization=self.organization, inspection_id=inspection_id)
        if inspection is None:
            raise NotFound("Inspection not found.")
        return Response(InspectionDetailSerializer(inspection).data)


class InspectionAgreementView(TenantAPIView):
    """PAY-3: send an e-sign agreement to the customer; view its status."""

    required_permissions = {"GET": "inspection.view", "POST": "inspection.create"}

    def get(self, request, organization_id, inspection_id):
        from ..models import InspectionAgreement

        a = InspectionAgreement.objects.filter(
            organization=self.organization, inspection_id=inspection_id
        ).first()
        if a is None:
            return Response({"exists": False})
        return Response({"exists": True, "signed": a.is_signed, "signer_name": a.signer_name, "signed_at": a.signed_at})

    def post(self, request, organization_id, inspection_id):
        from ..services.agreement import RequestAgreementCommand, request_agreement

        agreement, _ = request_agreement(
            RequestAgreementCommand(
                organization_id=self.organization.id, inspection_id=inspection_id,
                body=request.data.get("body", ""),
            )
        )
        return Response({"sent": True, "signed": agreement.is_signed}, status=status.HTTP_201_CREATED)


class InspectionResponseView(TenantAPIView):
    """Autosave endpoint used during field execution."""

    required_permission = "inspection.complete"

    def put(self, request, organization_id, inspection_id):
        serializer = SaveResponseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        response = save_response(
            SaveResponseCommand(
                inspection_id=inspection_id,
                organization_id=self.organization.id,
                field_key=data["field_key"],
                value=data.get("value"),
                severity=data.get("severity", ""),
                recommendation=data.get("recommendation", ""),
            )
        )
        return Response(InspectionResponseSerializer(response).data)


class InspectionAssignView(TenantAPIView):
    required_permission = "inspection.assign"

    def post(self, request, organization_id, inspection_id):
        serializer = AssignInspectorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        inspection = assign_inspector(
            AssignInspectorCommand(
                inspection_id=inspection_id,
                organization_id=self.organization.id,
                assignee_id=serializer.validated_data["assigned_to"],
            )
        )
        return Response(InspectionDetailSerializer(inspection).data)


class _TransitionView(TenantAPIView):
    """Base for simple lifecycle actions."""

    service = None
    required_permission = None

    def post(self, request, organization_id, inspection_id):
        inspection = self.service(
            InspectionActionCommand(
                inspection_id=inspection_id,
                organization_id=self.organization.id,
                actor_id=request.user.id,
            )
        )
        return Response(InspectionDetailSerializer(inspection).data)


class InspectionSubmitView(_TransitionView):
    required_permission = "inspection.complete"
    service = staticmethod(submit_inspection)


class InspectionReviewView(_TransitionView):
    required_permission = "inspection.review"
    service = staticmethod(start_review)


class InspectionApproveView(_TransitionView):
    required_permission = "inspection.review"
    service = staticmethod(approve_inspection)


class InspectionPublishView(_TransitionView):
    required_permission = "inspection.publish"
    service = staticmethod(publish_inspection)


class InspectionCancelView(_TransitionView):
    required_permission = "inspection.assign"
    service = staticmethod(cancel_inspection)


class InspectionReopenView(_TransitionView):
    required_permission = "inspection.review"
    service = staticmethod(reopen_for_edits)


class InspectionSendView(_TransitionView):
    """FLOW-4: one-click send to client (finalize + publish + email + quote)."""

    required_permission = "inspection.publish"
    service = staticmethod(send_to_client)
