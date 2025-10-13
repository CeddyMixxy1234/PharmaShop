from django import forms
from .models import Inventory

class InventoryImportForm(forms.Form):
    csv_file = forms.FileField(label="Select CSV File", help_text="Upload a CSV file containing inventory data.")
