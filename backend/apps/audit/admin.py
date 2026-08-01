from django.contrib import admin

from .models import AuditEvent


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = ["action", "organization", "actor", "object_type", "object_id", "created_at"]
    list_filter = ["action", "object_type"]
    search_fields = ["object_id", "request_id"]
    readonly_fields = [f.name for f in AuditEvent._meta.fields]

    # Append-only: no manual creation, editing, or deletion via the admin.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
