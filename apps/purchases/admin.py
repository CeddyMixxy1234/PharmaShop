from django.contrib import admin
from import_export.admin import ImportExportModelAdmin
from .models import Purchase, PurchaseItem
from .resources import PurchaseResource

class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 0
    fields = ('medicine', 'lot_number', 'expiry_date', 'quantity', 'cost_price', 'selling_price', 'display_subtotal') # Use display_subtotal here
    readonly_fields = ('display_subtotal',)

    def display_subtotal(self, obj):
        return obj.subtotal
    display_subtotal.short_description = "Subtotal"

@admin.register(Purchase)
class PurchaseAdmin(ImportExportModelAdmin):
    resource_class = PurchaseResource
    list_display = ('invoice_number', 'supplier', 'purchase_date', 'total_amount', 'received_by')
    search_fields = ('invoice_number', 'supplier__name', 'received_by__username')
    list_filter = ('supplier', 'purchase_date', 'received_by')
    inlines = [PurchaseItemInline]
    raw_id_fields = ('supplier', 'received_by')
