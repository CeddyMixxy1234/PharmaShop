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

from .models import Medicine, Category, Manufacturer
from .forms import MedicineForm, MedicineImportForm

class MedicineListView(LoginRequiredMixin, ListView):
    model = Medicine
    template_name = 'medicines/medicine_list.html'
    context_object_name = 'medicines'
    paginate_by = 10 # Add pagination

    def get_queryset(self):
        queryset = super().get_queryset().select_related('category', 'manufacturer')

        # Search functionality
        search_query = self.request.GET.get('q')
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) |
                Q(generic_name__icontains=search_query) |
                Q(brand__icontains=search_query) |
                Q(sku__icontains=search_query)
            )

        # Filter functionality
        category_id = self.request.GET.get('category')
        manufacturer_id = self.request.GET.get('manufacturer')
        form_type = self.request.GET.get('form_type')
        is_active = self.request.GET.get('is_active')

        if category_id:
            queryset = queryset.filter(category_id=category_id)
        if manufacturer_id:
            queryset = queryset.filter(manufacturer_id=manufacturer_id)
        if form_type:
            queryset = queryset.filter(form=form_type)
        if is_active is not None:
            queryset = queryset.filter(is_active=(is_active.lower() == 'true'))

        return queryset.order_by('name') # Default ordering

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['manufacturers'] = Manufacturer.objects.all()
        context['forms'] = Medicine.FORM_CHOICES
        context['current_search_query'] = self.request.GET.get('q', '')
        context['current_category'] = self.request.GET.get('category', '')
        context['current_manufacturer'] = self.request.GET.get('manufacturer', '')
        context['current_form_type'] = self.request.GET.get('form_type', '')
        context['current_is_active'] = self.request.GET.get('is_active', '')
        return context

class MedicineDetailView(LoginRequiredMixin, DetailView):
    model = Medicine
    template_name = 'medicines/medicine_detail.html'

class MedicineCreateView(ManagerRequiredMixin, CreateView):
    model = Medicine
    form_class = MedicineForm
    template_name = 'medicines/medicine_form.html'
    success_url = reverse_lazy('medicines:medicine-list')

class MedicineUpdateView(ManagerRequiredMixin, UpdateView):
    model = Medicine
    form_class = MedicineForm
    template_name = 'medicines/medicine_form.html'
    success_url = reverse_lazy('medicines:medicine-list')

class MedicineDeleteView(AdminRequiredMixin, DeleteView):
    model = Medicine
    template_name = 'medicines/medicine_confirm_delete.html'
    success_url = reverse_lazy('medicines:medicine-list')

class MedicineImportView(ManagerRequiredMixin, View):
    template_name = 'medicines/medicine_import.html'

    def get(self, request, *args, **kwargs):
        form = MedicineImportForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request, *args, **kwargs):
        form = MedicineImportForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = TextIOWrapper(request.FILES['csv_file'].file, encoding='utf-8')
            reader = csv.DictReader(csv_file)
            
            created_count = 0
            updated_count = 0
            errors = []

            required_headers = [
                'Medicine Name', 'Brand Name', 'SKU', 'Category', 'Manufacturer',
                'Strength', 'Form', 'Pack Size', 'Reorder Level', 'Is Active'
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
                            medicine_name = row.get('Medicine Name')
                            generic_name = row.get('Generic Name', '')
                            brand = row.get('Brand Name')
                            sku = row.get('SKU')
                            category_name = row.get('Category')
                            manufacturer_name = row.get('Manufacturer')
                            dosage_strength = row.get('Strength')
                            form_type = row.get('Form')
                            pack_size = row.get('Pack Size')
                            barcode = row.get('Barcode', '')
                            reorder_level_str = row.get('Reorder Level', '0')
                            is_active_str = row.get('Is Active', 'True')

                            # Basic validation for required fields
                            if not medicine_name: raise ValueError("'Medicine Name' is required.")
                            if not brand: raise ValueError("'Brand Name' is required.")
                            if not sku: raise ValueError("'SKU' is required.")
                            if not dosage_strength: raise ValueError("'Strength' is required.")
                            if not form_type: raise ValueError("'Form' is required.")
                            if not pack_size: raise ValueError("'Pack Size' is required.")
                            if not category_name: raise ValueError("'Category' is required.")
                            if not manufacturer_name: raise ValueError("'Manufacturer' is required.")

                            # Type conversions and specific validations
                            try:
                                reorder_level = int(reorder_level_str)
                            except ValueError:
                                raise ValueError(f"Invalid 'Reorder Level': {reorder_level_str}. Must be an integer.")
                            
                            is_active = is_active_str.lower() == 'true'

                            # Get or create Category
                            category, _ = Category.objects.get_or_create(name=category_name)
                            # Get or create Manufacturer
                            manufacturer, _ = Manufacturer.objects.get_or_create(name=manufacturer_name)

                            # Create or update Medicine
                            medicine, created = Medicine.objects.update_or_create(
                                sku=sku, # Use SKU as unique identifier for update_or_create
                                defaults={
                                    'name': medicine_name,
                                    'generic_name': generic_name,
                                    'brand': brand,
                                    'category': category,
                                    'manufacturer': manufacturer,
                                    'dosage_strength': dosage_strength,
                                    'form': form_type,
                                    'pack_size': pack_size,
                                    'barcode': barcode,
                                    'reorder_level': reorder_level,
                                    'is_active': is_active,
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
            
            return redirect(reverse_lazy('medicines:medicine-list'))
        else:
            messages.error(request, "Please correct the error in the form.")
        return render(request, self.template_name, {'form': form})

def medicine_export_csv(request):
    # Only Managers and Admins can export CSV
    if not (request.user.is_authenticated and (request.user.userprofile.role == 'ADMIN' or request.user.userprofile.role == 'MANAGER')):
        messages.error(request, "You do not have permission to export CSV.")
        return redirect(reverse_lazy('medicines:medicine-list'))

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="medicines.csv"'

    writer = csv.writer(response)
    writer.writerow(['Medicine Name', 'Generic Name', 'Brand Name', 'SKU', 'Category', 'Manufacturer', 'Strength', 'Form', 'Pack Size', 'Barcode', 'Reorder Level', 'Is Active'])

    medicines = Medicine.objects.all().select_related('category', 'manufacturer')
    for medicine in medicines:
        writer.writerow([
            medicine.name,
            medicine.generic_name,
            medicine.brand,
            medicine.sku,
            medicine.category.name if medicine.category else '',
            medicine.manufacturer.name if medicine.manufacturer else '',
            medicine.dosage_strength,
            medicine.form,
            medicine.pack_size,
            medicine.barcode,
            medicine.reorder_level,
            medicine.is_active,
        ])
    return response

def medicine_sample_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="medicine_sample.csv"'

    writer = csv.writer(response)
    writer.writerow(['Medicine Name', 'Generic Name', 'Brand Name', 'SKU', 'Category', 'Manufacturer', 'Strength', 'Form', 'Pack Size', 'Barcode', 'Reorder Level', 'Is Active'])
    writer.writerow(['Paracetamol', 'Paracetamol', 'Panadol', 'PAN001', 'Analgesics (Pain Relievers)', 'GSK', '500mg', 'TABLET', '100 Tabs', '1234567890123', '50', 'True'])
    writer.writerow(['Amoxicillin', 'Amoxicillin', 'Amoxil', 'AMX002', 'Antibiotics', 'Pfizer', '250mg', 'CAPSULE', '20 Caps', '', '20', 'True'])
    return response
