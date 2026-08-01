from django.contrib import admin

from .models import CatalogItem, Quote, QuoteLineItem


@admin.register(CatalogItem)
class CatalogItemAdmin(admin.ModelAdmin):
    list_display = ["name", "organization", "unit_price", "finding_category", "is_active"]
    list_filter = ["organization", "is_active"]
    search_fields = ["name", "sku"]


class QuoteLineItemInline(admin.TabularInline):
    model = QuoteLineItem
    extra = 0


@admin.register(Quote)
class QuoteAdmin(admin.ModelAdmin):
    list_display = ["number", "organization", "customer", "status", "total"]
    list_filter = ["organization", "status"]
    search_fields = ["number"]
    inlines = [QuoteLineItemInline]
    readonly_fields = ["public_token_hash", "subtotal", "tax_amount", "total"]
