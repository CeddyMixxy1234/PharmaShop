from django.contrib import admin
from import_export.admin import ImportExportModelAdmin # Only import ImportExportModelAdmin
from .models import Purchase, PurchaseItem
from .resources import PurchaseResource # Only import PurchaseResource

class PurchaseItemInline(admin.TabularInline): # Use ImportExportTabularInline
    model = PurchaseItem
    # Removed: resource_class = PurchaseItemResource (not applicable for standard inline)
    extra = 0 # Don't show empty forms by default
    fields = ('medicine', 'lot_number', 'expiry_date', 'quantity', 'cost_price', 'selling_price', 'subtotal') # Added subtotal to fields
    # Removed: readonly_fields = ('subtotal',)

@admin.register(Purchase)
class PurchaseAdmin(ImportExportModelAdmin): # Inherit from ImportExportModelAdmin
    resource_class = PurchaseResource # Link to PurchaseResource
    list_display = ('invoice_number', 'supplier', 'purchase_date', 'total_amount', 'received_by')
    search_fields = ('invoice_number', 'supplier__name', 'received_by__username')
    list_filter = ('supplier', 'purchase_date', 'received_by')
    inlines = [PurchaseItemInline] # Add PurchaseItem as an inline
    raw_id_fields = ('supplier', 'received_by')

# Note: PurchaseItem is managed via PurchaseAdmin inline, so no separate @admin.register(PurchaseItem)
