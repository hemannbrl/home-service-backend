from django.contrib import admin

from .models import Property


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ["address_line1", "city", "organization", "customer", "property_type"]
    list_filter = ["organization", "property_type"]
    search_fields = ["address_line1", "city", "postal_code"]
    raw_id_fields = ["customer"]
