from django.contrib import admin
from import_export.admin import ImportExportModelAdmin # Import ImportExportModelAdmin
from .models import Medicine, Category, Manufacturer
from .resources import MedicineResource, CategoryResource, ManufacturerResource # Import resources

@admin.register(Category)
class CategoryAdmin(ImportExportModelAdmin): # Inherit from ImportExportModelAdmin
    resource_class = CategoryResource # Link to CategoryResource
    list_display = ('name', 'description')
    search_fields = ('name',)

@admin.register(Manufacturer)
class ManufacturerAdmin(ImportExportModelAdmin): # Inherit from ImportExportModelAdmin
    resource_class = ManufacturerResource # Link to ManufacturerResource
    list_display = ('name', 'contact_person', 'phone', 'email')
    search_fields = ('name', 'contact_person')

@admin.register(Medicine)
class MedicineAdmin(ImportExportModelAdmin): # Inherit from ImportExportModelAdmin
    resource_class = MedicineResource # Link to MedicineResource
    list_display = ('name', 'generic_name', 'brand', 'category', 'manufacturer', 'dosage_strength', 'form', 'pack_size', 'reorder_level', 'is_active')
    search_fields = ('name', 'generic_name', 'brand', 'sku')
    list_filter = ('category', 'manufacturer', 'form', 'is_active')
    raw_id_fields = ('category', 'manufacturer')
