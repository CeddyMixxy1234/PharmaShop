from django.urls import path
from .views import (
    SupplierListView,
    SupplierDetailView,
    SupplierCreateView,
    SupplierUpdateView,
    SupplierDeleteView,
    SupplierImportView,
    supplier_export_csv,
    supplier_sample_csv,
)

app_name = 'suppliers'

urlpatterns = [
    path('', SupplierListView.as_view(), name='supplier-list'),
    path('<int:pk>/', SupplierDetailView.as_view(), name='supplier-detail'),
    path('add/', SupplierCreateView.as_view(), name='supplier-create'),
    path('<int:pk>/edit/', SupplierUpdateView.as_view(), name='supplier-update'), # Corrected typo here
    path('<int:pk>/delete/', SupplierDeleteView.as_view(), name='supplier-delete'),
    path('import-csv/', SupplierImportView.as_view(), name='supplier-import'),
    path('export-csv/', supplier_export_csv, name='supplier-export'),
    path('sample-csv/', supplier_sample_csv, name='supplier-sample-csv'),
]
