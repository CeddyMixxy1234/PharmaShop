from django.urls import path
from .views import (
    InventoryListView,
    LowStockView,
    NearExpiryView,
    InventoryImportView,
    inventory_export_csv,
    inventory_sample_csv, # Import the new function-based view
)

app_name = 'inventory'

urlpatterns = [
    path('', InventoryListView.as_view(), name='inventory-list'),
    path('low-stock/', LowStockView.as_view(), name='low-stock-list'),
    path('near-expiry/', NearExpiryView.as_view(), name='near-expiry-list'),
    path('import-csv/', InventoryImportView.as_view(), name='inventory-import'),
    path('export-csv/', inventory_export_csv, name='inventory-export'),
    path('sample-csv/', inventory_sample_csv, name='inventory-sample-csv'), # New URL for sample CSV
]
