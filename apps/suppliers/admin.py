from django.contrib import admin
from import_export.admin import ImportExportModelAdmin # Import ImportExportModelAdmin
from .models import Supplier
from .resources import SupplierResource # Import SupplierResource

@admin.register(Supplier)
class SupplierAdmin(ImportExportModelAdmin): # Inherit from ImportExportModelAdmin
    resource_class = SupplierResource # Link to SupplierResource
    list_display = ('name', 'contact_name', 'phone', 'email', 'address')
    search_fields = ('name', 'contact_name', 'phone', 'email')
