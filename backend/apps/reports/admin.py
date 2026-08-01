from django.contrib import admin

from .models import Report, ReportAccessLog, ReportComment


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ["id", "organization", "inspection", "version", "status", "published_at"]
    list_filter = ["organization", "status"]
    readonly_fields = ["html_snapshot", "snapshot_data", "public_token_hash"]
    raw_id_fields = ["inspection"]


@admin.register(ReportComment)
class ReportCommentAdmin(admin.ModelAdmin):
    list_display = ["report", "author_name", "created_at"]


@admin.register(ReportAccessLog)
class ReportAccessLogAdmin(admin.ModelAdmin):
    list_display = ["report", "action", "ip_address", "created_at"]
    list_filter = ["action"]
