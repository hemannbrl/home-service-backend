from rest_framework import status
from rest_framework.response import Response

from apps.findings.api.serializers import FindingSerializer
from shared.exceptions import ValidationError
from shared.tenancy import TenantAPIView

from ..budget import ai_usage_stats, spend_this_month_cents
from ..models import OrgAISettings
from ..services.field_capture import (
    create_finding_from_ai_request,
    draft_finding_from_note,
    draft_finding_from_photo,
    rewrite_finding,
)
from ..services.generate_summary import (
    GenerateSummaryCommand,
    accept_ai_request,
    generate_summary,
)
from ..services.quote_ai import homeowner_narrative
from ..services.top_of_funnel import (
    create_template_from_ai_request,
    draft_marketing,
    generate_template,
    parse_intake,
)
from .serializers import AIRequestSerializer


class GenerateSummaryView(TenantAPIView):
    # Drafting report content is part of the review workflow.
    required_permission = "inspection.review"

    def post(self, request, organization_id, inspection_id):
        ai_request = generate_summary(
            GenerateSummaryCommand(
                organization_id=self.organization.id,
                inspection_id=inspection_id,
                requested_by_id=request.user.id,
            )
        )
        return Response(
            AIRequestSerializer(ai_request).data, status=status.HTTP_201_CREATED
        )


class AcceptAIRequestView(TenantAPIView):
    required_permission = "inspection.review"

    def post(self, request, organization_id, request_id):
        ai_request = accept_ai_request(
            request_id=request_id,
            organization_id=self.organization.id,
            accepted_by_id=request.user.id,
        )
        return Response(AIRequestSerializer(ai_request).data)


class DraftFindingView(TenantAPIView):
    """Draft a structured finding from a raw note (voice-transcribed or typed)."""

    required_permission = "inspection.review"

    def post(self, request, organization_id, inspection_id):
        ai_request = draft_finding_from_note(
            organization_id=self.organization.id,
            inspection_id=inspection_id,
            note=request.data.get("note", ""),
            requested_by_id=request.user.id,
            client_key=request.data.get("client_key", ""),
        )
        return Response(AIRequestSerializer(ai_request).data, status=status.HTTP_201_CREATED)


class PhotoFindingView(TenantAPIView):
    """Draft a structured finding from a photo (vision)."""

    required_permission = "inspection.review"

    def post(self, request, organization_id, inspection_id):
        ai_request = draft_finding_from_photo(
            organization_id=self.organization.id,
            inspection_id=inspection_id,
            image_b64=request.data.get("image_b64", ""),
            requested_by_id=request.user.id,
            client_key=request.data.get("client_key", ""),
        )
        return Response(AIRequestSerializer(ai_request).data, status=status.HTTP_201_CREATED)


class RewriteFindingView(TenantAPIView):
    """Rewrite a rough finding into clean customer-facing language."""

    required_permission = "inspection.review"

    def post(self, request, organization_id, inspection_id):
        ai_request = rewrite_finding(
            organization_id=self.organization.id,
            inspection_id=inspection_id,
            title=request.data.get("title", ""),
            note=request.data.get("note", ""),
            requested_by_id=request.user.id,
        )
        return Response(AIRequestSerializer(ai_request).data, status=status.HTTP_201_CREATED)


class ConfirmFindingDraftView(TenantAPIView):
    """Confirm a finding draft (with optional edits) into a real finding."""

    required_permission = "inspection.review"

    def post(self, request, organization_id, request_id):
        finding = create_finding_from_ai_request(
            request_id=request_id,
            organization_id=self.organization.id,
            accepted_by_id=request.user.id,
            overrides=request.data.get("overrides") or None,
        )
        return Response(FindingSerializer(finding).data, status=status.HTTP_201_CREATED)


class HomeownerNarrativeView(TenantAPIView):
    """Draft a homeowner-friendly narrative of the inspection."""

    required_permission = "inspection.review"

    def post(self, request, organization_id, inspection_id):
        ai_request = homeowner_narrative(
            organization_id=self.organization.id,
            inspection_id=inspection_id,
            requested_by_id=request.user.id,
        )
        return Response(AIRequestSerializer(ai_request).data, status=status.HTTP_201_CREATED)


class ParseIntakeView(TenantAPIView):
    """Parse a freeform homeowner request into structured contact/booking fields."""

    required_permission = "customer.manage"

    def post(self, request, organization_id):
        ai_request = parse_intake(
            organization_id=self.organization.id,
            text=request.data.get("text", ""),
            requested_by_id=request.user.id,
        )
        return Response(AIRequestSerializer(ai_request).data, status=status.HTTP_201_CREATED)


class GenerateTemplateView(TenantAPIView):
    """Generate an inspection template from a short description."""

    required_permission = "template.manage"

    def post(self, request, organization_id):
        ai_request = generate_template(
            organization_id=self.organization.id,
            prompt=request.data.get("prompt", ""),
            requested_by_id=request.user.id,
        )
        return Response(AIRequestSerializer(ai_request).data, status=status.HTTP_201_CREATED)


class ConfirmTemplateView(TenantAPIView):
    """Confirm a generated template into a real draft template."""

    required_permission = "template.manage"

    def post(self, request, organization_id, request_id):
        version = create_template_from_ai_request(
            request_id=request_id,
            organization_id=self.organization.id,
            accepted_by_id=request.user.id,
        )
        return Response({"template_version_id": str(version.id)}, status=status.HTTP_201_CREATED)


class DraftMarketingView(TenantAPIView):
    """Draft a marketing campaign email from a goal."""

    required_permission = "customer.manage"

    def post(self, request, organization_id):
        ai_request = draft_marketing(
            organization_id=self.organization.id,
            goal=request.data.get("goal", ""),
            requested_by_id=request.user.id,
        )
        return Response(AIRequestSerializer(ai_request).data, status=status.HTTP_201_CREATED)


class OrgAISettingsView(TenantAPIView):
    """Read/update the org's AI kill switch + monthly budget, with current spend."""

    required_permissions = {"GET": "member.view", "PATCH": "organization.manage"}

    def _payload(self, settings):
        return {
            "enabled": settings.enabled if settings else True,
            "monthly_budget_cents": settings.monthly_budget_cents if settings else 0,
            "spend_this_month_cents": spend_this_month_cents(self.organization.id),
        }

    def get(self, request, organization_id):
        settings = OrgAISettings.objects.filter(organization_id=self.organization.id).first()
        return Response(self._payload(settings))

    def patch(self, request, organization_id):
        settings, _ = OrgAISettings.objects.get_or_create(organization_id=self.organization.id)
        if "enabled" in request.data:
            settings.enabled = bool(request.data["enabled"])
        if "monthly_budget_cents" in request.data:
            try:
                settings.monthly_budget_cents = max(0, int(request.data["monthly_budget_cents"]))
            except (TypeError, ValueError) as exc:
                raise ValidationError("Invalid budget.") from exc
        settings.save()
        return Response(self._payload(settings))


class AIUsageView(TenantAPIView):
    """AI usage + draft-quality (edit-rate) stats for the org."""

    required_permission = "member.view"

    def get(self, request, organization_id):
        return Response(ai_usage_stats(self.organization.id))
