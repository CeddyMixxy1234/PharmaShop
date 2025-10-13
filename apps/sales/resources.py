from import_export import resources, fields
from import_export.widgets import ForeignKeyWidget
from django.contrib.auth import get_user_model
from .models import Sale, SaleItem
from apps.medicines.models import Medicine
from apps.inventory.models import Inventory

User = get_user_model()

class SaleResource(resources.ModelResource):
    sold_by = fields.Field(
        column_name='sold_by_username',
        attribute='sold_by',
        widget=ForeignKeyWidget(User, 'username'))

    class Meta:
        model = Sale
        fields = (
            'id', 'invoice_number', 'date', 'sold_by', 
            'total_amount', 'payment_method'
        )
        export_order = (
            'id', 'invoice_number', 'date', 'sold_by', 
            'total_amount', 'payment_method'
        )
        import_id_fields = ('invoice_number',)
        skip_unchanged = True
        report_skipped = True

class SaleItemResource(resources.ModelResource):
    sale = fields.Field(
        column_name='sale_invoice_number',
        attribute='sale',
        widget=ForeignKeyWidget(Sale, 'invoice_number'))
    medicine = fields.Field(
        column_name='medicine_sku',
        attribute='medicine',
        widget=ForeignKeyWidget(Medicine, 'sku'))
    batch = fields.Field(
        column_name='batch_lot_number',
        attribute='batch',
        widget=ForeignKeyWidget(Inventory, 'lot_number')) # Removed blank=True

    class Meta:
        model = SaleItem
        fields = (
            'id', 'sale', 'medicine', 'batch', 'quantity', 
            'unit_price', 'subtotal'
        )
        export_order = (
            'id', 'sale', 'medicine', 'batch', 'quantity', 
            'unit_price', 'subtotal'
        )
        # Import for SaleItem is complex due to stock decrement, usually not done via admin import
        # We'll primarily focus on export for SaleItem via admin
        skip_unchanged = True
        report_skipped = True
