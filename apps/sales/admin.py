from django.contrib import admin
from import_export.admin import ImportExportModelAdmin
from .models import Sale, SaleItem
from .resources import SaleResource

class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0
    fields = ('medicine', 'batch', 'quantity', 'unit_price', 'display_subtotal') # Use display_subtotal here
    readonly_fields = ('display_subtotal',)

    def display_subtotal(self, obj):
        return obj.subtotal
    display_subtotal.short_description = "Subtotal"

@admin.register(Sale)
class SaleAdmin(ImportExportModelAdmin):
    resource_class = SaleResource
    list_display = ('invoice_number', 'date', 'sold_by', 'total_amount', 'payment_method')
    search_fields = ('invoice_number', 'sold_by__username')
    list_filter = ('payment_method', 'date', 'sold_by')
    inlines = [SaleItemInline]
    raw_id_fields = ('sold_by',)
