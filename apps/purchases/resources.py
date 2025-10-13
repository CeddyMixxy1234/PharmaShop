from import_export import resources, fields
from import_export.widgets import ForeignKeyWidget
from django.contrib.auth import get_user_model
from .models import Purchase, PurchaseItem
from apps.suppliers.models import Supplier
from apps.medicines.models import Medicine

User = get_user_model()

class PurchaseResource(resources.ModelResource):
    supplier = fields.Field(
        column_name='supplier_name',
        attribute='supplier',
        widget=ForeignKeyWidget(Supplier, 'name'))
    received_by = fields.Field(
        column_name='received_by_username',
        attribute='received_by',
        widget=ForeignKeyWidget(User, 'username'))

    class Meta:
        model = Purchase
        fields = (
            'id', 'supplier', 'invoice_number', 'purchase_date', 
            'total_amount', 'received_by', 'notes'
        )
        export_order = (
            'id', 'supplier', 'invoice_number', 'purchase_date', 
            'total_amount', 'received_by', 'notes'
        )
        import_id_fields = ('invoice_number',)
        skip_unchanged = True
        report_skipped = True

class PurchaseItemResource(resources.ModelResource):
    purchase = fields.Field(
        column_name='purchase_invoice_number',
        attribute='purchase',
        widget=ForeignKeyWidget(Purchase, 'invoice_number'))
    medicine = fields.Field(
        column_name='medicine_sku',
        attribute='medicine',
        widget=ForeignKeyWidget(Medicine, 'sku'))

    class Meta:
        model = PurchaseItem
        fields = (
            'id', 'purchase', 'medicine', 'lot_number', 'expiry_date', 
            'quantity', 'cost_price', 'selling_price', 'subtotal'
        )
        export_order = (
            'id', 'purchase', 'medicine', 'lot_number', 'expiry_date', 
            'quantity', 'cost_price', 'selling_price', 'subtotal'
        )
        import_id_fields = ('purchase', 'medicine', 'lot_number') # Composite key for uniqueness
        skip_unchanged = True
        report_skipped = True
