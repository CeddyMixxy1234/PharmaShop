import csv
from io import TextIOWrapper
from datetime import datetime
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, View
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import HttpResponse
from django.db import transaction
from django.db.models import F, Q
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.accounts.mixins import AdminRequiredMixin, ManagerRequiredMixin

from .models import Purchase, PurchaseItem
from .forms import PurchaseForm, PurchaseImportForm, PurchaseItemFormSet
from .services import create_purchase # Import the new service function
from apps.suppliers.models import Supplier
from apps.medicines.models import Medicine
from apps.inventory.models import Inventory

class PurchaseListView(LoginRequiredMixin, ListView):
    model = Purchase
    template_name = 'purchases/purchase_list.html'
    context_object_name = 'purchases'
    paginate_by = 10

    def get_queryset(self):
        queryset = super().get_queryset().select_related('supplier', 'received_by')

        # Search functionality
        search_query = self.request.GET.get('q')
        if search_query:
            queryset = queryset.filter(
                Q(invoice_number__icontains=search_query) |
                Q(supplier__name__icontains=search_query) |
                Q(received_by__username__icontains=search_query)
            )

        # Filter functionality
        supplier_id = self.request.GET.get('supplier')
        min_date = self.request.GET.get('min_date')
        max_date = self.request.GET.get('max_date')

        if supplier_id:
            queryset = queryset.filter(supplier_id=supplier_id)
        if min_date:
            try:
                min_date_obj = datetime.strptime(min_date, '%Y-%m-%d').date()
                queryset = queryset.filter(purchase_date__gte=min_date_obj)
            except ValueError: pass
        if max_date:
            try:
                max_date_obj = datetime.strptime(max_date, '%Y-%m-%d').date()
                queryset = queryset.filter(purchase_date__lte=max_date_obj)
            except ValueError: pass

        return queryset.order_by('-purchase_date') # Default ordering

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['suppliers'] = Supplier.objects.all()
        context['current_search_query'] = self.request.GET.get('q', '')
        context['current_supplier'] = self.request.GET.get('supplier', '')
        context['current_min_date'] = self.request.GET.get('min_date', '')
        context['current_max_date'] = self.request.GET.get('max_date', '')
        return context

class PurchaseDetailView(LoginRequiredMixin, DetailView):
    model = Purchase
    template_name = 'purchases/purchase_detail.html'
    context_object_name = 'purchase'

class PurchaseCreateView(ManagerRequiredMixin, View):
    template_name = 'purchases/purchase_form.html'

    def get(self, request, *args, **kwargs):
        form = PurchaseForm()
        formset = PurchaseItemFormSet(queryset=PurchaseItem.objects.none())
        suppliers = Supplier.objects.all()
        medicines = Medicine.objects.filter(is_active=True)
        return render(request, self.template_name, {
            'form': form,
            'formset': formset,
            'suppliers': suppliers,
            'medicines': medicines,
        })

    def post(self, request, *args, **kwargs):
        form = PurchaseForm(request.POST)
        formset = PurchaseItemFormSet(request.POST)

        if form.is_valid() and formset.is_valid():
            supplier = form.cleaned_data['supplier']
            invoice_number = form.cleaned_data['invoice_number']
            notes = form.cleaned_data['notes']
            
            items_data = []
            for item_form in formset:
                if item_form.cleaned_data.get('medicine') and item_form.cleaned_data.get('quantity') and item_form.cleaned_data.get('cost_price') and item_form.cleaned_data.get('lot_number') and item_form.cleaned_data.get('expiry_date'):
                    items_data.append({
                        'medicine_id': item_form.cleaned_data['medicine'].id,
                        'quantity': item_form.cleaned_data['quantity'],
                        'cost_price': item_form.cleaned_data['cost_price'],
                        'selling_price': item_form.cleaned_data.get('selling_price'),
                        'lot_number': item_form.cleaned_data['lot_number'],
                        'expiry_date': item_form.cleaned_data['expiry_date'],
                    })
            
            if not items_data:
                messages.error(request, "Please add at least one item to the purchase.")
                return self.get(request)

            try:
                purchase = create_purchase(
                    supplier=supplier,
                    invoice_number=invoice_number,
                    received_by=request.user, # Assuming user is logged in
                    notes=notes,
                    items_data=items_data
                )
                messages.success(request, f"Purchase {purchase.invoice_number} recorded successfully!")
                return redirect(reverse_lazy('purchases:purchase-detail', kwargs={'pk': purchase.pk}))
            except Exception as e:
                messages.error(request, f"An unexpected error occurred: {e}")
        else:
            messages.error(request, "Please correct the errors below.")
        
        suppliers = Supplier.objects.all()
        medicines = Medicine.objects.filter(is_active=True)
        return render(request, self.template_name, {
            'form': form,
            'formset': formset,
            'suppliers': suppliers,
            'medicines': medicines,
        })

class PurchaseImportView(ManagerRequiredMixin, View):
    template_name = 'purchases/purchase_import.html'

    def get(self, request, *args, **kwargs):
        form = PurchaseImportForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request, *args, **kwargs):
        form = PurchaseImportForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = TextIOWrapper(request.FILES['csv_file'].file, encoding='utf-8')
            reader = csv.DictReader(csv_file)
            
            created_count = 0
            updated_count = 0
            errors = []

            required_headers = [
                'Supplier Name', 'Invoice Number', 'Purchase Date', 'Medicine SKU', 
                'Quantity', 'Cost Price', 'Selling Price', 'Lot Number', 'Expiry Date', 'Notes'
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
                            # Required fields for Purchase and PurchaseItem
                            supplier_name = row.get('Supplier Name')
                            invoice_number = row.get('Invoice Number')
                            medicine_sku = row.get('Medicine SKU')
                            quantity_str = row.get('Quantity', '0')
                            cost_price_str = row.get('Cost Price', '0')
                            selling_price_str = row.get('Selling Price', '0')
                            lot_number = row.get('Lot Number')
                            expiry_date_str = row.get('Expiry Date')
                            purchase_date_str = row.get('Purchase Date', datetime.now().strftime('%Y-%m-%d'))
                            notes = row.get('Notes', '')

                            # Basic validation for required fields
                            if not supplier_name: raise ValueError("'Supplier Name' is required.")
                            if not invoice_number: raise ValueError("'Invoice Number' is required.")
                            if not medicine_sku: raise ValueError("'Medicine SKU' is required.")
                            if not lot_number: raise ValueError("'Lot Number' is required.")
                            if not expiry_date_str: raise ValueError("'Expiry Date' is required.")
                            if not quantity_str: raise ValueError("'Quantity' is required.")
                            if not cost_price_str: raise ValueError("'Cost Price' is required.")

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

                            selling_price = None
                            if selling_price_str:
                                try:
                                    selling_price = float(selling_price_str)
                                    if selling_price < 0: raise ValueError("Selling Price cannot be negative.")
                                except ValueError:
                                    raise ValueError(f"Invalid 'Selling Price': {selling_price_str}. Must be a number.")

                            # Get Supplier
                            try:
                                supplier = Supplier.objects.get(name=supplier_name)
                            except Supplier.DoesNotExist:
                                raise ValueError(f"Supplier '{supplier_name}' not found.")
                            
                            # Get Medicine
                            try:
                                medicine = Medicine.objects.get(sku=medicine_sku)
                            except Medicine.DoesNotExist:
                                raise ValueError(f"Medicine with SKU '{medicine_sku}' not found.")

                            # Parse dates
                            try:
                                expiry_date = datetime.strptime(expiry_date_str, '%Y-%m-%d').date()
                                purchase_date = datetime.strptime(purchase_date_str, '%Y-%m-%d').date()
                            except ValueError:
                                raise ValueError(f"Invalid date format. Expected YYYY-MM-DD.")

                            # Find or create the main Purchase record
                            purchase, purchase_created = Purchase.objects.get_or_create(
                                invoice_number=invoice_number,
                                defaults={
                                    'supplier': supplier,
                                    'purchase_date': purchase_date,
                                    'received_by': request.user, # Assuming user is logged in
                                    'notes': notes,
                                }
                            )
                            if not purchase_created: # If purchase already exists, update its supplier/date if different
                                if purchase.supplier != supplier or purchase.purchase_date != purchase_date:
                                    messages.warning(request, f"Row {row_num}: Purchase with Invoice Number '{invoice_number}' already exists. Updating details.")
                                    purchase.supplier = supplier
                                    purchase.purchase_date = purchase_date
                                    purchase.notes = notes
                                    purchase.save()

                            # Create PurchaseItem
                            purchase_item, item_created = PurchaseItem.objects.update_or_create(
                                purchase=purchase,
                                medicine=medicine,
                                lot_number=lot_number,
                                defaults={
                                    'quantity': quantity,
                                    'cost_price': cost_price,
                                    'selling_price': selling_price,
                                    'expiry_date': expiry_date,
                                }
                            )

                            # Update Inventory (similar to create_purchase service logic)
                            inventory_item, inv_created = Inventory.objects.get_or_create(
                                medicine=medicine,
                                lot_number=lot_number,
                                defaults={
                                    'expiry_date': expiry_date,
                                    'quantity': quantity,
                                    'cost_price': cost_price,
                                    'selling_price': selling_price if selling_price else cost_price * 1.2, # Default markup
                                }
                            )
                            if not inv_created:
                                # If item exists, update quantity and potentially prices/expiry
                                old_quantity = inventory_item.quantity
                                inventory_item.quantity = F('quantity') + quantity
                                inventory_item.cost_price = cost_price
                                if selling_price: 
                                    inventory_item.selling_price = selling_price
                                inventory_item.expiry_date = expiry_date
                                inventory_item.save()
                                inventory_item.refresh_from_db()
                            
                            # Update total amount for the purchase
                            purchase.total_amount = F('total_amount') + (quantity * cost_price)
                            purchase.save()
                            purchase.refresh_from_db()

                            if purchase_created or item_created:
                                created_count += 1
                            else:
                                updated_count += 1

                        except Exception as e:
                            errors.append(f"Row {row_num}: Error - {e}. Data: {row}")
            except Exception as e:
                messages.error(request, f"An unexpected error occurred during import: {e}")
                return render(request, self.template_name, {'form': form})
            
            if created_count or updated_count:
                messages.success(request, f"Successfully imported. Purchases created/updated: {created_count + updated_count}.")
            if errors:
                for error_msg in errors:
                    messages.error(request, error_msg)
            
            return redirect(reverse_lazy('purchases:purchase-list'))
        else:
            messages.error(request, "Please correct the error in the form.")
        return render(request, self.template_name, {'form': form})

def purchase_export_csv(request):
    # Only Managers and Admins can export CSV
    if not (request.user.is_authenticated and (request.user.userprofile.role == 'ADMIN' or request.user.userprofile.role == 'MANAGER')):
        messages.error(request, "You do not have permission to export CSV.")
        return redirect(reverse_lazy('purchases:purchase-list'))

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="purchases.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Supplier Name', 'Invoice Number', 'Purchase Date', 'Medicine SKU', 'Medicine Name', 
        'Lot Number', 'Expiry Date', 'Quantity', 'Cost Price', 'Selling Price', 'Notes'
    ])

    purchase_items = PurchaseItem.objects.all().select_related('purchase__supplier', 'medicine')
    for item in purchase_items:
        writer.writerow([
            item.purchase.supplier.name if item.purchase.supplier else '',
            item.purchase.invoice_number,
            item.purchase.purchase_date.strftime('%Y-%m-%d'),
            item.medicine.sku,
            item.medicine.name,
            item.lot_number,
            item.expiry_date.strftime('%Y-%m-%d'),
            item.quantity,
            item.cost_price,
            item.selling_price,
            item.purchase.notes,
        ])
    return response

def purchase_sample_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="purchase_sample.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Supplier Name', 'Invoice Number', 'Purchase Date', 'Medicine SKU', 'Quantity', 
        'Cost Price', 'Selling Price', 'Lot Number', 'Expiry Date', 'Notes'
    ])
    writer.writerow([
        'Pharma Distributors', 'INV-20230101-001', '2023-01-01', 'PAN001', '100', 
        '5.00', '7.50', 'LOTABC', '2025-12-31', 'Initial stock purchase'
    ])
    writer.writerow([
        'MediSupply Inc.', 'INV-20230105-002', '2023-01-05', 'AMX002', '50', 
        '12.50', '18.00', 'BATCHXYZ', '2024-11-30', 'Restock antibiotics'
    ])
    return response
