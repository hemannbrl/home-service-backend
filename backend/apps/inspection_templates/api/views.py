from rest_framework import status
from rest_framework.response import Response

from shared.exceptions import NotFound
from shared.tenancy import TenantAPIView

from ..selectors import get_template, get_version, list_templates
from ..services.manage_template import (
    CreateTemplateCommand,
    create_new_version,
    create_template,
    publish_version,
    update_draft_schema,
)
from .serializers import (
    CreateTemplateSerializer,
    InspectionTemplateSerializer,
    TemplateVersionSerializer,
    UpdateSchemaSerializer,
)


class TemplateListView(TenantAPIView):
    def get(self, request, organization_id):
        if not self.membership.has_permission("template.view"):
            return Response(status=status.HTTP_403_FORBIDDEN)
        templates = list_templates(organization=self.organization)
        return Response(InspectionTemplateSerializer(templates, many=True).data)

    def post(self, request, organization_id):
        if not self.membership.has_permission("template.manage"):
            return Response(status=status.HTTP_403_FORBIDDEN)
        serializer = CreateTemplateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        version = create_template(
            CreateTemplateCommand(
                organization_id=self.organization.id,
                name=serializer.validated_data["name"],
                industry=serializer.validated_data.get("industry", ""),
                schema=serializer.validated_data.get("schema") or {"sections": []},
            )
        )
        return Response(
            TemplateVersionSerializer(version).data, status=status.HTTP_201_CREATED
        )


class TemplateDetailView(TenantAPIView):
    required_permission = "template.view"

    def get(self, request, organization_id, template_id):
        template = get_template(organization=self.organization, template_id=template_id)
        if template is None:
            raise NotFound("Template not found.")
        return Response(InspectionTemplateSerializer(template).data)


class TemplateNewVersionView(TenantAPIView):
    required_permission = "template.manage"

    def post(self, request, organization_id, template_id):
        version = create_new_version(
            template_id=template_id, organization_id=self.organization.id
        )
        return Response(
            TemplateVersionSerializer(version).data, status=status.HTTP_201_CREATED
        )


class TemplateVersionDetailView(TenantAPIView):
    def get(self, request, organization_id, version_id):
        if not self.membership.has_permission("template.view"):
            return Response(status=status.HTTP_403_FORBIDDEN)
        version = get_version(organization=self.organization, version_id=version_id)
        if version is None:
            raise NotFound("Template version not found.")
        return Response(TemplateVersionSerializer(version).data)

    def patch(self, request, organization_id, version_id):
        if not self.membership.has_permission("template.manage"):
            return Response(status=status.HTTP_403_FORBIDDEN)
        serializer = UpdateSchemaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        version = update_draft_schema(
            version_id=version_id,
            organization_id=self.organization.id,
            schema=serializer.validated_data["schema"],
        )
        return Response(TemplateVersionSerializer(version).data)


class TemplateVersionPublishView(TenantAPIView):
    required_permission = "template.manage"

    def post(self, request, organization_id, version_id):
        version = publish_version(
            version_id=version_id, organization_id=self.organization.id
        )
        return Response(TemplateVersionSerializer(version).data)


class StarterTemplateListView(TenantAPIView):
    """List available starter templates, trade-matched first."""

    required_permission = "template.view"

    def get(self, request, organization_id):
        from ..starter_templates import list_starters

        return Response(list_starters(trade=self.organization.trade_type))


class UseStarterTemplateView(TenantAPIView):
    """Create an editable DRAFT template from a starter."""

    required_permission = "template.manage"

    def post(self, request, organization_id, key):
        from ..starter_templates import get_starter

        starter = get_starter(key)
        if starter is None:
            raise NotFound("Starter template not found.")
        version = create_template(
            CreateTemplateCommand(
                organization_id=self.organization.id,
                name=starter["name"],
                industry=starter["industry"],
                schema=starter["schema"],
            )
        )
        return Response(TemplateVersionSerializer(version).data, status=status.HTTP_201_CREATED)
