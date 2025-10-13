import csv
from io import TextIOWrapper
from datetime import datetime
from django.urls import reverse_lazy
from django.views.generic import ListView, View
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import HttpResponse
from django.db.models import F, Q # Import Q object for complex lookups
from django.utils import timezone
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.accounts.mixins import AdminRequiredMixin, ManagerRequiredMixin

from .models import Inventory
from .forms import InventoryImportForm
from apps.medicines.models import Medicine

class InventoryListView(LoginRequiredMixin, ListView):
    model = Inventory
    template_name = 'inventory/inventory_list.html'
    context_object_name = 'inventory_items'
    paginate_by = 10

    def get_queryset(self):
        queryset = super().get_queryset().select_related('medicine')

        # Always filter out expired items and those with zero quantity
        queryset = queryset.filter(quantity__gt=0, expiry_date__gte=timezone.now().date())

        # Search functionality
        search_query = self.request.GET.get('q')
        if search_query:
            queryset = queryset.filter(
                Q(medicine__name__icontains=search_query) |
                Q(medicine__sku__icontains=search_query) |
                Q(lot_number__icontains=search_query)
            )

        # Filter functionality
        warehouse = self.request.GET.get('warehouse')
        min_quantity = self.request.GET.get('min_quantity')
        max_quantity = self.request.GET.get('max_quantity')
        min_expiry_date = self.request.GET.get('min_expiry_date')
        max_expiry_date = self.request.GET.get('max_expiry_date')

        if warehouse:
            queryset = queryset.filter(warehouse=warehouse)
        if min_quantity:
            try:
                queryset = queryset.filter(quantity__gte=float(min_quantity))
            except ValueError: pass # Ignore invalid input
        if max_quantity:
            try:
                queryset = queryset.filter(quantity__lte=float(max_quantity))
            except ValueError: pass # Ignore invalid input
        if min_expiry_date:
            try:
                queryset = queryset.filter(expiry_date__gte=datetime.strptime(min_expiry_date, '%Y-%m-%d').date())
            except ValueError: pass
        if max_expiry_date:
            try:
                queryset = queryset.filter(expiry_date__lte=datetime.strptime(max_expiry_date, '%Y-%m-%d').date())
            except ValueError: pass

        return queryset.order_by('medicine__name', 'expiry_date') # Default ordering

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['warehouses'] = Inventory.objects.order_by('warehouse').values_list('warehouse', flat=True).distinct()
        context['current_search_query'] = self.request.GET.get('q', '')
        context['current_warehouse'] = self.request.GET.get('warehouse', '')
        context['current_min_quantity'] = self.request.GET.get('min_quantity', '')
        context['current_max_quantity'] = self.request.GET.get('max_quantity', '')
        context['current_min_expiry_date'] = self.request.GET.get('min_expiry_date', '')
        context['current_max_expiry_date'] = self.request.GET.get('max_expiry_date', '')
        return context

class LowStockView(LoginRequiredMixin, ListView):
    model = Inventory
    template_name = 'inventory/low_stock_list.html'
    context_object_name = 'inventory_items'

    def get_queryset(self):
        # Assuming a threshold of 10 for low stock
        return Inventory.objects.select_related('medicine').filter(quantity__lte=10, expiry_date__gte=timezone.now().date()).order_by('quantity')

class NearExpiryView(LoginRequiredMixin, ListView):
    model = Inventory
    template_name = 'inventory/near_expiry_list.html'
    context_object_name = 'inventory_items'

    def get_queryset(self):
        # Assuming a 60-day threshold for near expiry
        today = timezone.now().date()
        sixty_days_from_now = today + timezone.timedelta(days=60)
        return Inventory.objects.select_related('medicine').filter(
            quantity__gt=0,
            expiry_date__gte=today,
            expiry_date__lte=sixty_days_from_now
        ).order_by('expiry_date')

class InventoryImportView(ManagerRequiredMixin, View):
    template_name = 'inventory/inventory_import.html'

    def get(self, request, *args, **kwargs):
        form = InventoryImportForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request, *args, **kwargs):
        form = InventoryImportForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = TextIOWrapper(request.FILES['csv_file'].file, encoding='utf-8')
            reader = csv.DictReader(csv_file)
            
            created_count = 0
            updated_count = 0
            errors = []

            required_headers = [
                'Medicine SKU', 'Lot Number', 'Expiry Date', 'Quantity', 
                'Cost Price', 'Selling Price', 'Warehouse'
            ]
            # Check for missing headers
            if not all(header in reader.fieldnames for header in required_headers):
                missing_headers = [header for header in required_headers if header not in reader.fieldnames]
                messages.error(request, f"Missing required CSV headers: {', '.join(missing_headers)}.")
                return render(request, self.template_name, {'form': form})

            try:
                with transaction.atomic():
                    for i, row in enumerate(reader):
                        row_num = i + 2 # Account for header row
                        try:
                            # Required fields for Inventory
                            medicine_sku = row.get('Medicine SKU')
                            lot_number = row.get('Lot Number')
                            expiry_date_str = row.get('Expiry Date')
                            quantity_str = row.get('Quantity', '0')
                            cost_price_str = row.get('Cost Price', '0')
                            selling_price_str = row.get('Selling Price', '0')
                            warehouse = row.get('Warehouse', 'Main Store')

                            # Basic validation for required fields
                            if not medicine_sku: raise ValueError("'Medicine SKU' is required.")
                            if not lot_number: raise ValueError("'Lot Number' is required.")
                            if not expiry_date_str: raise ValueError("'Expiry Date' is required.")
                            if not quantity_str: raise ValueError("'Quantity' is required.")
                            if not cost_price_str: raise ValueError("'Cost Price' is required.")
                            if not selling_price_str: raise ValueError("'Selling Price' is required.")

                            # Type conversions and specific validations
                            try:
                                quantity = float(quantity_str)
                                if quantity <= 0: raise ValueError("Quantity must be greater than 0.")
                            except ValueError:
                                raise ValueError(f"Invalid 'Quantity': {quantity_str}. Must be a number greater than 0.")
                            
                            try:
                                cost_price = float(cost_price_str)
                                if cost_price < 0: raise ValueError("Cost Price cannot be negative.")
                            except ValueError:
                                raise ValueError(f"Invalid 'Cost Price': {cost_price_str}. Must be a number.")

                            try:
                                selling_price = float(selling_price_str)
                                if selling_price < 0: raise ValueError("Selling Price cannot be negative.")
                            except ValueError:
                                raise ValueError(f"Invalid 'Selling Price': {selling_price_str}. Must be a number.")

                            # Find the medicine by SKU
                            try:
                                medicine = Medicine.objects.get(sku=medicine_sku)
                            except Medicine.DoesNotExist:
                                raise ValueError(f"Medicine with SKU '{medicine_sku}' not found.")

                            # Parse expiry date
                            try:
                                expiry_date = datetime.strptime(expiry_date_str, '%Y-%m-%d').date()
                            except ValueError:
                                raise ValueError(f"Invalid Expiry Date format '{expiry_date_str}'. Expected YYYY-MM-DD.")

                            # Create or update Inventory item
                            inventory_item, created = Inventory.objects.update_or_create(
                                medicine=medicine,
                                lot_number=lot_number,
                                defaults={
                                    'expiry_date': expiry_date,
                                    'quantity': quantity,
                                    'cost_price': cost_price,
                                    'selling_price': selling_price,
                                    'warehouse': warehouse,
                                }
                            )
                            if created:
                                created_count += 1
                            else:
                                updated_count += 1
                        except Exception as e:
                            errors.append(f"Row {row_num}: Error - {e}. Data: {row}")
            except Exception as e:
                messages.error(request, f"An unexpected error occurred during import: {e}")
                return render(request, self.template_name, {'form': form})
            
            if created_count or updated_count:
                messages.success(request, f"Successfully imported. Created: {created_count}, Updated: {updated_count}.")
            if errors:
                for error_msg in errors:
                    messages.error(request, error_msg)
            
            return redirect(reverse_lazy('inventory:inventory-list'))
        else:
            messages.error(request, "Please correct the error in the form.")
        return render(request, self.template_name, {'form': form})

def inventory_export_csv(request):
    # Only Managers and Admins can export CSV
    if not (request.user.is_authenticated and (request.user.userprofile.role == 'ADMIN' or request.user.userprofile.role == 'MANAGER')):
        messages.error(request, "You do not have permission to export CSV.")
        return redirect(reverse_lazy('inventory:inventory-list'))

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="inventory.csv"'

    writer = csv.writer(response)
    writer.writerow(['Medicine SKU', 'Medicine Name', 'Lot Number', 'Expiry Date', 'Quantity', 'Cost Price', 'Selling Price', 'Warehouse'])

    inventory_items = Inventory.objects.all().select_related('medicine')
    for item in inventory_items:
        writer.writerow([
            item.medicine.sku,
            item.medicine.name,
            item.lot_number,
            item.expiry_date.strftime('%Y-%m-%d'),
            item.quantity,
            item.cost_price,
            item.selling_price,
            item.warehouse,
        ])
    return response

def inventory_sample_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="inventory_sample.csv"'

    writer = csv.writer(response)
    writer.writerow(['Medicine SKU', 'Lot Number', 'Expiry Date', 'Quantity', 'Cost Price', 'Selling Price', 'Warehouse'])
    writer.writerow(['PAN001', 'LOT123', '2025-12-31', '100', '5.00', '7.50', 'Main Store'])
    writer.writerow(['AMX002', 'BATCHA', '2024-11-15', '50', '12.50', '18.00', 'Main Store'])
    return response
