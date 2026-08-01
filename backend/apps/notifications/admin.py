from django.contrib import admin

from .models import Notification, OutboxEvent


@admin.register(OutboxEvent)
class OutboxEventAdmin(admin.ModelAdmin):
    list_display = ["event_type", "status", "attempts", "organization", "created_at"]
    list_filter = ["status", "event_type"]
    readonly_fields = ["event_type", "payload", "organization"]


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["subject", "recipient_email", "status", "sent_at"]
    list_filter = ["status"]
    search_fields = ["recipient_email", "subject"]
