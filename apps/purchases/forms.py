from django import forms
from django.forms import inlineformset_factory
from .models import Purchase, PurchaseItem

class PurchaseForm(forms.ModelForm):
    class Meta:
        model = Purchase
        fields = ['supplier', 'invoice_number', 'notes']
        widgets = {
            'supplier': forms.Select(attrs={'class': 'form-control'}),
            'invoice_number': forms.TextInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

class PurchaseItemForm(forms.ModelForm):
    class Meta:
        model = PurchaseItem
        fields = ['medicine', 'lot_number', 'expiry_date', 'quantity', 'cost_price', 'selling_price']

# Create the FormSet
PurchaseItemFormSet = inlineformset_factory(
    Purchase, 
    PurchaseItem, 
    form=PurchaseItemForm, 
    extra=1, 
    can_delete=True
)

class PurchaseImportForm(forms.Form):
    csv_file = forms.FileField(label="Select CSV File", help_text="Upload a CSV file containing purchase data.")
