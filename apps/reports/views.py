from django.shortcuts import render
from django.views.generic import View
from django.db.models import Sum, F, Q, Count
from django.db.models.functions import TruncDay, TruncMonth
from django.utils import timezone
from datetime import timedelta, datetime
from django.http import HttpResponse, JsonResponse
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.accounts.mixins import AdminRequiredMixin, ManagerRequiredMixin, CashierRequiredMixin

from apps.sales.models import Sale, SaleItem
from apps.purchases.models import Purchase, PurchaseItem
from apps.inventory.models import Inventory
from apps.medicines.models import Medicine
from apps.suppliers.models import Supplier

class ReportDashboardView(LoginRequiredMixin, View):
    template_name = 'reports/report_dashboard.html'

    def get(self, request, *args, **kwargs):
        today = timezone.now().date()
        daily_sales = Sale.objects.filter(date__date=today).aggregate(total=Sum('total_amount'))['total'] or 0
        low_stock_count = Inventory.objects.filter(quantity__lte=10, expiry_date__gte=today).count()
        sixty_days_from_now = today + timedelta(days=60)
        near_expiry_count = Inventory.objects.filter(
            expiry_date__gte=today,
            expiry_date__lte=sixty_days_from_now
        ).count()

        context = {
            'daily_sales': daily_sales,
            'low_stock_count': low_stock_count,
            'near_expiry_count': near_expiry_count,
        }
        return render(request, self.template_name, context)

class DailySalesReportView(LoginRequiredMixin, View):
    template_name = 'reports/daily_sales_report.html'

    def get(self, request, *args, **kwargs):
        today = timezone.now().date()
        period = request.GET.get('period', 'daily') # Default to daily
        report_title = "Sales Report"

        start_date = None
        end_date = None

        if period == 'daily':
            start_date = end_date = today
            report_title = f"Sales for Today ({today.strftime('%b %d, %Y')})"
        elif period == 'weekly':
            start_date = today - timedelta(days=today.weekday())
            end_date = start_date + timedelta(days=6)
            report_title = f"This Week's Sales ({start_date.strftime('%b %d')} - {end_date.strftime('%b %d, %Y')})"
        elif period == 'monthly':
            start_date = today.replace(day=1)
            end_date = today
            report_title = f"This Month's Sales ({today.strftime('%B %Y')})"
        else: # Custom date range
            start_date_str = request.GET.get('start_date')
            end_date_str = request.GET.get('end_date')
            if start_date_str and end_date_str:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                report_title = f"Sales from {start_date.strftime('%b %d, %Y')} to {end_date.strftime('%b %d, %Y')}"
            else:
                start_date = end_date = today
                report_title = f"Sales for Today ({today.strftime('%b %d, %Y')})"

        sales = Sale.objects.filter(date__date__range=[start_date, end_date]).order_by('-date').select_related('sold_by')

        search_query = self.request.GET.get('q')
        if search_query:
            sales = sales.filter(
                Q(invoice_number__icontains=search_query) |
                Q(sold_by__username__icontains=search_query)
            )

        payment_method = self.request.GET.get('payment_method')
        if payment_method:
            sales = sales.filter(payment_method=payment_method)

        total_sales_amount = sales.aggregate(total=Sum('total_amount'))['total'] or 0

        context = {
            'report_title': report_title,
            'sales': sales,
            'total_sales_amount': total_sales_amount,
            'payment_methods': Sale.PAYMENT_METHOD_CHOICES,
            'current_period': period,
            'current_search_query': search_query or '',
            'current_payment_method': payment_method or '',
            'start_date': start_date.strftime('%Y-%m-%d') if start_date else '',
            'end_date': end_date.strftime('%Y-%m-%d') if end_date else '',
        }
        return render(request, self.template_name, context)

class StockSummaryReportView(LoginRequiredMixin, View):
    template_name = 'reports/stock_summary_report.html'

    def get(self, request, *args, **kwargs):
        inventory_summary = Inventory.objects.filter(quantity__gt=0, expiry_date__gte=timezone.now().date()).select_related('medicine').order_by('medicine__name', 'expiry_date')

        search_query = self.request.GET.get('q')
        if search_query:
            inventory_summary = inventory_summary.filter(
                Q(medicine__name__icontains=search_query) |
                Q(medicine__sku__icontains=search_query) |
                Q(lot_number__icontains=search_query)
            )

        warehouse = self.request.GET.get('warehouse')
        if warehouse:
            inventory_summary = inventory_summary.filter(warehouse=warehouse)

        inventory_summary = inventory_summary.annotate(
            total_cost=F('quantity') * F('cost_price'),
            total_selling_price=F('quantity') * F('selling_price')
        )
        
        total_cost_value = inventory_summary.aggregate(total=Sum('total_cost'))['total'] or 0
        total_selling_value = inventory_summary.aggregate(total=Sum('total_selling_price'))['total'] or 0

        context = {
            'inventory_summary': inventory_summary,
            'total_cost_value': total_cost_value,
            'total_selling_value': total_selling_value,
            'warehouses': Inventory.objects.order_by('warehouse').values_list('warehouse', flat=True).distinct(),
            'current_search_query': search_query or '',
            'current_warehouse': warehouse or '',
        }
        return render(request, self.template_name, context)

class NearExpiryReportView(LoginRequiredMixin, View):
    template_name = 'reports/near_expiry_report.html'

    def get(self, request, *args, **kwargs):
        today = timezone.now().date()
        sixty_days_from_now = today + timedelta(days=60)
        near_expiry_items = Inventory.objects.filter(quantity__gt=0,
            expiry_date__gte=today,
            expiry_date__lte=sixty_days_from_now
        ).select_related('medicine').order_by('expiry_date')

        search_query = self.request.GET.get('q')
        if search_query:
            near_expiry_items = near_expiry_items.filter(
                Q(medicine__name__icontains=search_query) |
                Q(medicine__sku__icontains=search_query) |
                Q(lot_number__icontains=search_query)
            )

        context = {
            'near_expiry_items': near_expiry_items,
            'report_period': 60,
            'current_search_query': search_query or '',
        }
        return render(request, self.template_name, context)

class LowStockReportView(LoginRequiredMixin, View):
    template_name = 'reports/low_stock_report.html'

    def get(self, request, *args, **kwargs):
        low_stock_items = Inventory.objects.filter(quantity__lte=10, expiry_date__gte=timezone.now().date()).select_related('medicine').order_by('quantity')

        search_query = self.request.GET.get('q')
        if search_query:
            low_stock_items = low_stock_items.filter(
                Q(medicine__name__icontains=search_query) |
                Q(medicine__sku__icontains=search_query) |
                Q(lot_number__icontains=search_query)
            )

        context = {
            'low_stock_items': low_stock_items,
            'threshold': 10,
            'current_search_query': search_query or '',
        }
        return render(request, self.template_name, context)

class PurchaseHistoryReportView(LoginRequiredMixin, View):
    template_name = 'reports/purchase_history_report.html'

    def get(self, request, *args, **kwargs):
        purchases = Purchase.objects.all().select_related('supplier', 'received_by')

        search_query = self.request.GET.get('q')
        if search_query:
            purchases = purchases.filter(
                Q(invoice_number__icontains=search_query) |
                Q(supplier__name__icontains=search_query) |
                Q(received_by__username__icontains=search_query)
            )

        supplier_id = self.request.GET.get('supplier')
        min_date = self.request.GET.get('min_date')
        max_date = self.request.GET.get('max_date')

        if supplier_id:
            purchases = purchases.filter(supplier_id=supplier_id)
        if min_date:
            try:
                min_date_obj = datetime.strptime(min_date, '%Y-%m-%d').date()
                purchases = purchases.filter(purchase_date__gte=min_date_obj)
            except ValueError: pass
        if max_date:
            try:
                max_date_obj = datetime.strptime(max_date, '%Y-%m-%d').date()
                purchases = purchases.filter(purchase_date__lte=max_date_obj)
            except ValueError: pass

        context = {
            'purchases': purchases.order_by('-purchase_date'),
            'suppliers': Supplier.objects.all(),
            'current_search_query': search_query or '',
            'current_supplier': supplier_id or '',
            'current_min_date': min_date or '',
            'current_max_date': max_date or '',
        }
        return render(request, self.template_name, context)

def sales_chart_data(request):
    today = timezone.now()
    thirty_days_ago = today - timedelta(days=30)
    one_year_ago = today - timedelta(days=365)

    daily_sales_data = Sale.objects.filter(date__gte=thirty_days_ago)\
        .annotate(day=TruncDay('date'))\
        .values('day')\
        .annotate(total_sales=Sum('total_amount'))\
        .order_by('day')

    monthly_sales_data = Sale.objects.filter(date__gte=one_year_ago)\
        .annotate(month=TruncMonth('date'))\
        .values('month')\
        .annotate(total_sales=Sum('total_amount'))\
        .order_by('month')

    daily_labels = [sale['day'].strftime('%b %d') for sale in daily_sales_data]
    daily_totals = [float(sale['total_sales']) for sale in daily_sales_data]

    monthly_labels = [sale['month'].strftime('%b %Y') for sale in monthly_sales_data]
    monthly_totals = [float(sale['total_sales']) for sale in monthly_sales_data]

    data = {
        'daily_sales': {
            'labels': daily_labels,
            'data': daily_totals,
        },
        'monthly_sales': {
            'labels': monthly_labels,
            'data': monthly_totals,
        },
    }
    return JsonResponse(data)
