from import_export import resources, fields
from import_export.widgets import ForeignKeyWidget
from .models import Inventory
from apps.medicines.models import Medicine

class InventoryResource(resources.ModelResource):
    medicine = fields.Field(
        column_name='medicine_sku',
        attribute='medicine',
        widget=ForeignKeyWidget(Medicine, 'sku'))

    class Meta:
        model = Inventory
        fields = (
            'id', 'medicine', 'lot_number', 'expiry_date', 
            'quantity', 'cost_price', 'selling_price', 'warehouse'
        )
        export_order = (
            'id', 'medicine', 'lot_number', 'expiry_date', 
            'quantity', 'cost_price', 'selling_price', 'warehouse'
        )
        import_id_fields = ('medicine', 'lot_number') # Use medicine SKU and lot_number as unique identifier
        skip_unchanged = True
        report_skipped = True
