from django.contrib import admin

from .models import InspectionTemplate, TemplateVersion


class TemplateVersionInline(admin.TabularInline):
    model = TemplateVersion
    extra = 0
    fields = ["version_number", "status", "published_at"]
    readonly_fields = ["version_number", "status", "published_at"]


@admin.register(InspectionTemplate)
class InspectionTemplateAdmin(admin.ModelAdmin):
    list_display = ["name", "organization", "industry", "status"]
    list_filter = ["organization", "status", "industry"]
    search_fields = ["name"]
    inlines = [TemplateVersionInline]


@admin.register(TemplateVersion)
class TemplateVersionAdmin(admin.ModelAdmin):
    list_display = ["template", "version_number", "status", "published_at"]
    list_filter = ["status"]
