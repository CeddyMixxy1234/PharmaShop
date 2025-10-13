from django.urls import path
from .views import (
    PurchaseListView,
    PurchaseDetailView,
    PurchaseCreateView,
    PurchaseImportView,
    purchase_export_csv,
    purchase_sample_csv, # Import the new function-based view
)

app_name = 'purchases'

urlpatterns = [
    path('', PurchaseListView.as_view(), name='purchase-list'),
    path('<int:pk>/', PurchaseDetailView.as_view(), name='purchase-detail'),
    path('new/', PurchaseCreateView.as_view(), name='purchase-create'),
    path('import-csv/', PurchaseImportView.as_view(), name='purchase-import'),
    path('export-csv/', purchase_export_csv, name='purchase-export'),
    path('sample-csv/', purchase_sample_csv, name='purchase-sample-csv'), # New URL for sample CSV
]
