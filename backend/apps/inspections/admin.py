from django.contrib import admin

from .models import Inspection, InspectionResponse


class InspectionResponseInline(admin.TabularInline):
    model = InspectionResponse
    extra = 0


@admin.register(Inspection)
class InspectionAdmin(admin.ModelAdmin):
    list_display = ["reference", "organization", "status", "assigned_to", "created_at"]
    list_filter = ["organization", "status"]
    search_fields = ["reference"]
    raw_id_fields = ["property", "customer", "template_version", "assigned_to"]
    inlines = [InspectionResponseInline]
