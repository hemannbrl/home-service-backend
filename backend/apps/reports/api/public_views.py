"""Public, unauthenticated report portal.

Customers view a report with a long random token and no account. Every response is
rate limited and access is logged; failures are indistinguishable from "not found".
"""
from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from ..models import ReportComment
from ..services.public_access import log_access, resolve_public_report
from .serializers import PublicReportSerializer, ReportCommentSerializer


class PublicReportThrottle(AnonRateThrottle):
    scope = "public_report"


class PublicReportView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [PublicReportThrottle]

    def get(self, request, token):
        report = resolve_public_report(token)
        log_access(report, action="view", request=request)
        # Opening the link IS the receipt confirmation — the homeowner shouldn't
        # have to click anything. Record it once, on first open.
        if not report.access_logs.filter(action="confirm_receipt").exists():
            log_access(report, action="confirm_receipt", request=request)
        return Response(
            PublicReportSerializer(report, context={"request": request, "token": token}).data
        )


class PublicReportConfirmView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [PublicReportThrottle]

    def post(self, request, token):
        report = resolve_public_report(token)
        log_access(report, action="confirm_receipt", request=request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PublicReportCommentView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [PublicReportThrottle]

    def post(self, request, token):
        report = resolve_public_report(token)
        serializer = ReportCommentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = ReportComment.objects.create(
            report=report,
            author_name=serializer.validated_data.get("author_name", ""),
            body=serializer.validated_data["body"],
        )
        log_access(report, action="comment", request=request)
        return Response(ReportCommentSerializer(comment).data, status=status.HTTP_201_CREATED)


class PublicReportAskView(APIView):
    """Homeowner asks a question about their report; answered from its findings."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [PublicReportThrottle]

    def post(self, request, token):
        from apps.ai_assistance.services.report_qa import ask_report_question

        report = resolve_public_report(token)  # validates token before doing any work
        log_access(report, action="ask", request=request)
        ai_request = ask_report_question(token=token, question=request.data.get("question", ""))
        return Response({"answer": ai_request.output_json["answer"]})


class PublicRepairItemsView(APIView):
    """INSP-1: buyer/agent build their repair-request list off the public report."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [PublicReportThrottle]

    def post(self, request, token):
        from ..models import RepairRequestItem
        from .serializers import RepairItemSerializer

        report = resolve_public_report(token)
        d = request.data
        title = (d.get("title") or "").strip()
        if not title:
            return Response({"detail": "A title is required."}, status=status.HTTP_400_BAD_REQUEST)
        item = RepairRequestItem.objects.create(
            report=report,
            finding_id=str(d.get("finding_id") or ""),
            title=title[:500],
            severity=(d.get("severity") or "")[:32],
            action=d.get("action") or RepairRequestItem.REPAIR,
            note=(d.get("note") or ""),
            author_name=(d.get("author_name") or "")[:255],
        )
        log_access(report, action="repair_request", request=request)
        return Response(RepairItemSerializer(item).data, status=status.HTTP_201_CREATED)

    def delete(self, request, token, item_id):
        from ..models import RepairRequestItem

        report = resolve_public_report(token)
        RepairRequestItem.objects.filter(id=item_id, report=report).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


def public_report_pdf(request, token):
    """HSI-2: revocation-aware PDF proxy.

    Re-validates the public token on every request (published + not revoked + not
    expired), logs the download, then redirects to a short-lived signed object URL.
    A leaked link stops working the moment the report is revoked or expires.
    """
    from django.http import Http404, HttpResponseRedirect

    from shared.exceptions import NotFound
    from shared.storage import get_storage

    try:
        report = resolve_public_report(token)
    except NotFound as exc:
        raise Http404 from exc
    if not report.pdf_storage_key:
        raise Http404
    log_access(report, action="download", request=request)
    url = get_storage().generate_download_url(storage_key=report.pdf_storage_key, expires_in=120)
    return HttpResponseRedirect(url)


def public_report_media(request, token, asset_id):
    """HSI-33/HSI-2: revocation-aware image proxy for report photos.

    Validates the report token, confirms the asset belongs to the report's
    inspection and is ready, logs access, then redirects to a short-lived signed
    thumbnail URL.
    """
    from django.http import Http404, HttpResponseRedirect

    from apps.media.models import MediaAsset, ProcessingStatus
    from shared.exceptions import NotFound
    from shared.storage import get_storage

    try:
        report = resolve_public_report(token)
    except NotFound as exc:
        raise Http404 from exc
    asset = MediaAsset.objects.filter(
        id=asset_id,
        inspection_id=report.inspection_id,
        organization_id=report.organization_id,
        processing_status=ProcessingStatus.READY,
    ).first()
    if asset is None:
        raise Http404
    key = asset.thumbnail_key or asset.storage_key
    log_access(report, action="view_photo", request=request)
    return HttpResponseRedirect(get_storage().generate_download_url(storage_key=key, expires_in=300))
