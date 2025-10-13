import csv
from io import TextIOWrapper
from django.urls import reverse_lazy
from django.views.generic import (
    ListView, DetailView, CreateView, UpdateView, DeleteView, View
)
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import HttpResponse
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.accounts.mixins import AdminRequiredMixin, ManagerRequiredMixin
from django.db import transaction
from django.db.models import Q # Import Q object for complex lookups

from .models import Supplier
from .forms import SupplierForm, SupplierImportForm

class SupplierListView(LoginRequiredMixin, ListView):
    model = Supplier
    template_name = 'suppliers/supplier_list.html'
    context_object_name = 'suppliers'
    paginate_by = 10 # Add pagination

    def get_queryset(self):
        queryset = super().get_queryset()

        # Search functionality
        search_query = self.request.GET.get('q')
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) |
                Q(contact_name__icontains=search_query) |
                Q(email__icontains=search_query) |
                Q(phone__icontains=search_query)
            )
        return queryset.order_by('name') # Default ordering

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['current_search_query'] = self.request.GET.get('q', '')
        return context

class SupplierDetailView(LoginRequiredMixin, DetailView):
    model = Supplier
    template_name = 'suppliers/supplier_detail.html'

class SupplierCreateView(ManagerRequiredMixin, CreateView):
    model = Supplier
    form_class = SupplierForm
    template_name = 'suppliers/supplier_form.html'
    success_url = reverse_lazy('suppliers:supplier-list')

class SupplierUpdateView(ManagerRequiredMixin, UpdateView):
    model = Supplier
    form_class = SupplierForm
    template_name = 'suppliers/supplier_form.html'
    success_url = reverse_lazy('suppliers:supplier-list')

class SupplierDeleteView(AdminRequiredMixin, DeleteView):
    model = Supplier
    template_name = 'suppliers/supplier_confirm_delete.html'
    success_url = reverse_lazy('suppliers:supplier-list')

class SupplierImportView(ManagerRequiredMixin, View):
    template_name = 'suppliers/supplier_import.html'

    def get(self, request, *args, **kwargs):
        form = SupplierImportForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request, *args, **kwargs):
        form = SupplierImportForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = TextIOWrapper(request.FILES['csv_file'].file, encoding='utf-8')
            reader = csv.DictReader(csv_file)
            
            created_count = 0
            updated_count = 0
            errors = []

            required_headers = [
                'Name', 'Contact Name', 'Phone', 'Email', 'Address'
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
                            # Clean and prepare data
                            name = row.get('Name')
                            contact_name = row.get('Contact Name', '')
                            phone = row.get('Phone', '')
                            email = row.get('Email', '')
                            address = row.get('Address', '')

                            # Basic validation for required fields
                            if not name: raise ValueError("'Name' is required.")

                            # Create or update Supplier
                            supplier, created = Supplier.objects.update_or_create(
                                name=name, # Use Name as unique identifier for update_or_create
                                defaults={
                                    'contact_name': contact_name,
                                    'phone': phone,
                                    'email': email,
                                    'address': address,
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
            
            return redirect(reverse_lazy('suppliers:supplier-list'))
        else:
            messages.error(request, "Please correct the error in the form.")
        return render(request, self.template_name, {'form': form})

def supplier_export_csv(request):
    # Only Managers and Admins can export CSV
    if not (request.user.is_authenticated and (request.user.userprofile.role == 'ADMIN' or request.user.userprofile.role == 'MANAGER')):
        messages.error(request, "You do not have permission to export CSV.")
        return redirect(reverse_lazy('suppliers:supplier-list'))

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="suppliers.csv"'

    writer = csv.writer(response)
    writer.writerow(['Name', 'Contact Name', 'Phone', 'Email', 'Address'])

    suppliers = Supplier.objects.all()
    for supplier in suppliers:
        writer.writerow([
            supplier.name,
            supplier.contact_name,
            supplier.phone,
            supplier.email,
            supplier.address,
        ])
    return response

def supplier_sample_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="supplier_sample.csv"'

    writer = csv.writer(response)
    writer.writerow(['Name', 'Contact Name', 'Phone', 'Email', 'Address'])
    writer.writerow(['Pharma Distributors', 'John Doe', '123-456-7890', 'john.doe@example.com', '123 Pharma St, City, Country'])
    writer.writerow(['MediSupply Inc.', 'Jane Smith', '098-765-4321', 'jane.smith@example.com', '456 Health Ave, Town, Country'])
    return response
