from django import forms
from django.forms import inlineformset_factory
from .models import Sale, SaleItem
from apps.medicines.models import Medicine
from apps.inventory.models import Inventory
from django.utils import timezone # Import timezone

class SaleForm(forms.ModelForm):
    class Meta:
        model = Sale
        fields = ['payment_method']
        widgets = {
            'payment_method': forms.Select(attrs={'class': 'form-control form-control-sm'}), # Added class here
        }

class SaleItemForm(forms.ModelForm):
    medicine = forms.ModelChoiceField(
        queryset=Medicine.objects.filter(is_active=True).order_by('name'),
        empty_label="Select Medicine",
        widget=forms.Select(attrs={'class': 'form-control form-control-sm'}) # Added class here
    )
    batch = forms.ModelChoiceField(
        # Use timezone.now().date() for filtering expiry_date
        queryset=Inventory.objects.filter(quantity__gt=0, expiry_date__gte=timezone.now().date()).select_related('medicine').order_by('expiry_date'),
        empty_label="Select Batch (Optional)",
        required=False,
        widget=forms.Select(attrs={'class': 'form-control form-control-sm'}) # Added class here
    )
    quantity = forms.DecimalField(
        min_value=0.01,
        widget=forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '0.01'}) # Added class here
    )
    unit_price = forms.DecimalField(
        min_value=0.01,
        widget=forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '0.01'}) # Added class here
    )

    class Meta:
        model = SaleItem
        fields = ['medicine', 'batch', 'quantity', 'unit_price']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Dynamically set initial queryset for batch field if medicine is already selected
        if 'medicine' in self.initial:
            medicine_id = self.initial['medicine']
            self.fields['batch'].queryset = Inventory.objects.filter(
                medicine_id=medicine_id, quantity__gt=0, expiry_date__gte=timezone.now().date()
            ).order_by('expiry_date')
        elif self.instance.pk and self.instance.medicine:
            self.fields['batch'].queryset = Inventory.objects.filter(
                medicine=self.instance.medicine, quantity__gt=0, expiry_date__gte=timezone.now().date()
            ).order_by('expiry_date')

SaleItemFormSet = inlineformset_factory(Sale, SaleItem, form=SaleItemForm, extra=1, can_delete=True)
