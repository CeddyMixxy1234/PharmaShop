from import_export import resources, fields
from import_export.widgets import ForeignKeyWidget
from .models import Medicine, Category, Manufacturer

class CategoryResource(resources.ModelResource):
    class Meta:
        model = Category
        fields = ('id', 'name', 'description')
        export_order = ('id', 'name', 'description')

class ManufacturerResource(resources.ModelResource):
    class Meta:
        model = Manufacturer
        fields = ('id', 'name', 'contact_person', 'phone', 'email', 'address')
        export_order = ('id', 'name', 'contact_person', 'phone', 'email', 'address')

class MedicineResource(resources.ModelResource):
    category = fields.Field(
        column_name='category',
        attribute='category',
        widget=ForeignKeyWidget(Category, 'name'))
    manufacturer = fields.Field(
        column_name='manufacturer',
        attribute='manufacturer',
        widget=ForeignKeyWidget(Manufacturer, 'name'))

    class Meta:
        model = Medicine
        fields = (
            'id', 'name', 'generic_name', 'brand', 'sku', 'category', 
            'manufacturer', 'dosage_strength', 'form', 'pack_size', 
            'barcode', 'reorder_level', 'is_active'
        )
        export_order = (
            'id', 'name', 'generic_name', 'brand', 'sku', 'category', 
            'manufacturer', 'dosage_strength', 'form', 'pack_size', 
            'barcode', 'reorder_level', 'is_active'
        )
        import_id_fields = ('sku',)
        skip_unchanged = True
        report_skipped = True
