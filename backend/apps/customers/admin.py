from django.contrib import admin

from .models import Customer


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ["name", "organization", "email", "phone"]
    list_filter = ["organization", "preferred_contact_method"]
    search_fields = ["name", "email", "phone"]
