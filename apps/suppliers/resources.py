from import_export import resources
from .models import Supplier

class SupplierResource(resources.ModelResource):
    class Meta:
        model = Supplier
        fields = ('id', 'name', 'contact_name', 'phone', 'email', 'address')
        export_order = ('id', 'name', 'contact_name', 'phone', 'email', 'address')
        import_id_fields = ('name',)
        skip_unchanged = True
        report_skipped = True
