from django.urls import path
from .views import (
    MedicineListView,
    MedicineDetailView,
    MedicineCreateView,
    MedicineUpdateView,
    MedicineDeleteView,
    MedicineImportView,
    medicine_export_csv,
    medicine_sample_csv, # Import the new function-based view
)

app_name = 'medicines'

urlpatterns = [
    path('', MedicineListView.as_view(), name='medicine-list'),
    path('<int:pk>/', MedicineDetailView.as_view(), name='medicine-detail'),
    path('add/', MedicineCreateView.as_view(), name='medicine-create'),
    path('<int:pk>/edit/', MedicineUpdateView.as_view(), name='medicine-update'),
    path('<int:pk>/delete/', MedicineDeleteView.as_view(), name='medicine-delete'),
    path('import-csv/', MedicineImportView.as_view(), name='medicine-import'),
    path('export-csv/', medicine_export_csv, name='medicine-export'),
    path('sample-csv/', medicine_sample_csv, name='medicine-sample-csv'), # New URL for sample CSV
]
