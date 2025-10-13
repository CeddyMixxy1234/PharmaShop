from django.db import models
from django.contrib.auth import get_user_model
from apps.suppliers.models import Supplier
from apps.medicines.models import Medicine

User = get_user_model()

class Purchase(models.Model):
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name='purchases')
    invoice_number = models.CharField(max_length=100, unique=True)
    purchase_date = models.DateField(auto_now_add=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    received_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-purchase_date']

    def __str__(self):
        return f"Purchase {self.invoice_number} from {self.supplier.name}"

class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='items')
    medicine = models.ForeignKey(Medicine, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    cost_price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Cost per unit for this batch")
    selling_price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Suggested selling price per unit", null=True, blank=True)
    lot_number = models.CharField(max_length=50, help_text="Lot/Batch number for this purchased stock")
    expiry_date = models.DateField()

    def __str__(self):
        return f"{self.quantity} x {self.medicine.name} (Batch: {self.lot_number}) in Purchase {self.purchase.invoice_number}"
