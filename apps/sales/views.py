import csv
from io import TextIOWrapper
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, View
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.db.models import Q, Sum
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.accounts.mixins import AdminRequiredMixin, ManagerRequiredMixin, CashierRequiredMixin

from .models import Sale, SaleItem
from .services import create_sale
from apps.medicines.models import Medicine
from apps.inventory.models import Inventory
from .forms import SaleForm, SaleItemFormSet

class SaleListView(LoginRequiredMixin, ListView):
    model = Sale
    template_name = 'sales/sale_list.html'
    context_object_name = 'sales'
    paginate_by = 10

    def get_queryset(self):
        queryset = super().get_queryset().select_related('sold_by')

        # Search functionality
        search_query = self.request.GET.get('q')
        if search_query:
            queryset = queryset.filter(
                Q(invoice_number__icontains=search_query) |
                Q(sold_by__username__icontains=search_query)
            )

        # Filter functionality
        payment_method = self.request.GET.get('payment_method')
        min_date = self.request.GET.get('min_date')
        max_date = self.request.GET.get('max_date')

        if payment_method:
            queryset = queryset.filter(payment_method=payment_method)
        if min_date:
            try:
                min_date_obj = timezone.datetime.strptime(min_date, '%Y-%m-%d').date()
                queryset = queryset.filter(date__date__gte=min_date_obj)
            except ValueError: pass
        if max_date:
            try:
                max_date_obj = timezone.datetime.strptime(max_date, '%Y-%m-%d').date()
                queryset = queryset.filter(date__date__lte=max_date_obj)
            except ValueError: pass

        return queryset.order_by('-date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['payment_methods'] = Sale.PAYMENT_METHOD_CHOICES
        context['current_search_query'] = self.request.GET.get('q', '')
        context['current_payment_method'] = self.request.GET.get('payment_method', '')
        context['current_min_date'] = self.request.GET.get('min_date', '')
        context['current_max_date'] = self.request.GET.get('max_date', '')
        return context

class SaleDetailView(LoginRequiredMixin, DetailView):
    model = Sale
    template_name = 'sales/sale_detail.html'
    context_object_name = 'sale'

class SaleCreateView(CashierRequiredMixin, View):
    template_name = 'sales/sale_form.html'

    def get(self, request, *args, **kwargs):
        form = SaleForm()
        # Explicitly set prefix to 'items' to match POST data from JS
        formset = SaleItemFormSet(queryset=SaleItem.objects.none(), prefix='items') 
        medicines = Medicine.objects.filter(is_active=True)
        inventory_items = Inventory.objects.filter(quantity__gt=0, expiry_date__gte=timezone.now().date()).select_related('medicine')
        return render(request, self.template_name, {
            'form': form,
            'formset': formset,
            'medicines': medicines,
            'inventory_items': inventory_items,
        })

    def post(self, request, *args, **kwargs):
        form = SaleForm(request.POST)
        # Explicitly set prefix to 'items' to match POST data from JS
        formset = SaleItemFormSet(request.POST, prefix='items') 

        print("\n--- SaleCreateView POST Request Debug ---")
        print(f"Request POST data: {request.POST}")
        print(f"Is SaleForm valid? {form.is_valid()}")
        print(f"Is SaleItemFormSet valid? {formset.is_valid()}")

        if form.is_valid() and formset.is_valid():
            print("Both form and formset are valid.")
            payment_method = form.cleaned_data['payment_method']
            items_data = []
            for i, item_form in enumerate(formset):
                print(f"Processing item_form {i}:")
                print(f"  Cleaned data: {item_form.cleaned_data}")
                print(f"  Errors: {item_form.errors}")
                # Only process forms that are not marked for deletion and have actual data
                if not item_form.cleaned_data.get('DELETE', False) and item_form.cleaned_data.get('medicine') and item_form.cleaned_data.get('quantity') and item_form.cleaned_data.get('unit_price'):
                    items_data.append({
                        'medicine_id': item_form.cleaned_data['medicine'].id,
                        'quantity': item_form.cleaned_data['quantity'],
                        'unit_price': item_form.cleaned_data['unit_price'],
                        'batch_id': item_form.cleaned_data['batch'].id if item_form.cleaned_data.get('batch') else None,
                    })
            
            print(f"Items data prepared for service: {items_data}")

            if not items_data:
                messages.error(request, "Please add at least one item to the sale.")
                print("No items data found after formset validation.")
                # Re-render the form with existing data and error
                medicines = Medicine.objects.filter(is_active=True)
                inventory_items = Inventory.objects.filter(quantity__gt=0, expiry_date__gte=timezone.now().date()).select_related('medicine')
                return render(request, self.template_name, {
                    'form': form,
                    'formset': formset,
                    'medicines': medicines,
                    'inventory_items': inventory_items,
                })

            try:
                sale = create_sale(
                    sold_by=request.user, # Assuming user is logged in
                    payment_method=payment_method,
                    items_data=items_data
                )
                messages.success(request, f"Sale {sale.invoice_number} created successfully!")
                print(f"Sale {sale.invoice_number} created successfully.")
                return redirect(reverse_lazy('sales:sale-detail', kwargs={'pk': sale.pk}))
            except ValidationError as e:
                messages.error(request, f"Sale failed: {e.message}")
                print(f"ValidationError during sale creation: {e.message}")
            except Exception as e:
                messages.error(request, f"An unexpected error occurred: {e}")
                print(f"Unexpected error during sale creation: {e}")
        else:
            print("Form or formset is NOT valid.")
            if form.errors:
                print(f"SaleForm errors: {form.errors}")
            if formset.errors:
                print(f"SaleItemFormSet errors: {formset.errors}")
            messages.error(request, "Please correct the errors below.")
        
        medicines = Medicine.objects.filter(is_active=True)
        inventory_items = Inventory.objects.filter(quantity__gt=0, expiry_date__gte=timezone.now().date()).select_related('medicine')
        return render(request, self.template_name, {
            'form': form,
            'formset': formset,
            'medicines': medicines,
            'inventory_items': inventory_items,
        })

def get_medicine_batches(request):
    medicine_id = request.GET.get('medicine_id')
    batches = []
    if medicine_id:
        inventory_items = Inventory.objects.filter(
            medicine_id=medicine_id, 
            quantity__gt=0, 
            expiry_date__gte=timezone.now().date()
        ).order_by('expiry_date').select_related('medicine')

        for item in inventory_items:
            batches.append({
                'id': item.id,
                'lot_number': item.lot_number,
                'expiry_date': item.expiry_date.strftime('%Y-%m-%d'),
                'quantity': str(item.quantity),
                'selling_price': str(item.selling_price),
                'display': f"{item.lot_number} (Exp: {item.expiry_date.strftime('%Y-%m-%d')}, Qty: {item.quantity}, Price: {item.selling_price})"
            })
    return JsonResponse({'batches': batches})

def sale_export_csv(request):
    # Only Managers and Admins can export CSV
    if not (request.user.is_authenticated and (request.user.userprofile.role == 'ADMIN' or request.user.userprofile.role == 'MANAGER')):
        messages.error(request, "You do not have permission to export CSV.")
        return redirect(reverse_lazy('sales:sale-list'))

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="sales.csv"'

    writer = csv.writer(response)
    writer.writerow(['Invoice Number', 'Date', 'Sold By', 'Payment Method', 'Total Amount', 'Medicine', 'Batch', 'Quantity', 'Unit Price', 'Subtotal'])

    sales = Sale.objects.all().order_by('-date')
    for sale in sales:
        for item in sale.items.all():
            writer.writerow([
                sale.invoice_number,
                sale.date.strftime('%Y-%m-%d %H:%M'),
                sale.sold_by.username if sale.sold_by else 'N/A',
                sale.get_payment_method_display(),
                sale.total_amount,
                item.medicine.name,
                item.batch.lot_number if item.batch else 'N/A',
                item.quantity,
                item.unit_price,
                item.subtotal,
            ])
    return response

class SaleReceiptView(LoginRequiredMixin, DetailView):
    model = Sale
    template_name = 'sales/sale_receipt.html'
    context_object_name = 'sale'
    pk_url_kwarg = 'pk' # Ensure the primary key is correctly picked up

    def get_queryset(self):
        # Prefetch related items to avoid N+1 queries in the template
        return super().get_queryset().select_related('sold_by').prefetch_related('items__medicine', 'items__batch')
