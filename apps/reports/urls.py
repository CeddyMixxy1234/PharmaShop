from django.urls import path
from .views import (
    ReportDashboardView,
    DailySalesReportView,
    StockSummaryReportView,
    NearExpiryReportView,
    LowStockReportView,
    PurchaseHistoryReportView,
    sales_chart_data, # Import the new view
)

app_name = 'reports'

urlpatterns = [
    path('', ReportDashboardView.as_view(), name='report-dashboard'),
    path('daily-sales/', DailySalesReportView.as_view(), name='daily-sales-report'),
    path('stock-summary/', StockSummaryReportView.as_view(), name='stock-summary-report'),
    path('near-expiry/', NearExpiryReportView.as_view(), name='near-expiry-report'),
    path('low-stock/', LowStockReportView.as_view(), name='low-stock-report'),
    path('purchase-history/', PurchaseHistoryReportView.as_view(), name='purchase-history-report'),

    # API endpoint for chart data
    path('api/sales-chart-data/', sales_chart_data, name='sales-chart-data'),
]
