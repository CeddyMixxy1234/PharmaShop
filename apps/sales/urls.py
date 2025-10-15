from django.urls import path
from .views import (
    SaleListView,
    SaleDetailView,
    SaleCreateView,
    get_medicine_batches,
    sale_export_csv,
    SaleReceiptView, # Import the new view
)

app_name = 'sales'

urlpatterns = [
    path('', SaleListView.as_view(), name='sale-list'),
    path('<int:pk>/', SaleDetailView.as_view(), name='sale-detail'),
    path('new/', SaleCreateView.as_view(), name='sale-create'),
    path('ajax/get_batches/', get_medicine_batches, name='ajax_get_batches'),
    path('export-csv/', sale_export_csv, name='sale-export-csv'),
    path('<int:pk>/receipt/', SaleReceiptView.as_view(), name='sale-receipt'), # New URL for sale receipt
]
