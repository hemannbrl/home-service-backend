from django.contrib import admin

from .models import Finding


@admin.register(Finding)
class FindingAdmin(admin.ModelAdmin):
    list_display = ["title", "organization", "severity", "status", "estimated_urgency"]
    list_filter = ["organization", "severity", "status"]
    search_fields = ["title", "description"]
    raw_id_fields = ["inspection"]
