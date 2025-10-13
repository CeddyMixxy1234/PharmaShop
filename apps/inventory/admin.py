from django.contrib import admin
from import_export.admin import ImportExportModelAdmin # Import ImportExportModelAdmin
from .models import Inventory
from .resources import InventoryResource # Import InventoryResource

@admin.register(Inventory)
class InventoryAdmin(ImportExportModelAdmin): # Inherit from ImportExportModelAdmin
    resource_class = InventoryResource # Link to InventoryResource
    list_display = ('medicine', 'lot_number', 'expiry_date', 'quantity', 'cost_price', 'selling_price', 'warehouse')
    search_fields = ('medicine__name', 'medicine__sku', 'lot_number')
    list_filter = ('medicine__category', 'warehouse', 'expiry_date')
    raw_id_fields = ('medicine',)
