from django.contrib import admin
from import_export.admin import ImportExportModelAdmin # Only import ImportExportModelAdmin
from .models import Sale, SaleItem
from .resources import SaleResource # Only import SaleResource

class SaleItemInline(admin.TabularInline): # Changed to admin.TabularInline
    model = SaleItem
    # Removed: resource_class = SaleItemResource (not applicable for standard inline)
    extra = 0 # Don't show empty forms by default
    fields = ('medicine', 'batch', 'quantity', 'unit_price', 'subtotal')
    readonly_fields = ('subtotal',)

@admin.register(Sale)
class SaleAdmin(ImportExportModelAdmin): # Inherit from ImportExportModelAdmin
    resource_class = SaleResource # Link to SaleResource
    list_display = ('invoice_number', 'date', 'sold_by', 'total_amount', 'payment_method')
    search_fields = ('invoice_number', 'sold_by__username')
    list_filter = ('payment_method', 'date', 'sold_by')
    inlines = [SaleItemInline] # Add SaleItem as an inline
    raw_id_fields = ('sold_by',)

# Note: SaleItem is managed via SaleAdmin inline, so no separate @admin.register(SaleItem)
