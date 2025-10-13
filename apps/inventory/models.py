from django.db import models
from apps.medicines.models import Medicine

class Inventory(models.Model):
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE, related_name='inventory_items')
    lot_number = models.CharField(max_length=50, help_text="Unique lot or batch number for the stock item")
    expiry_date = models.DateField()
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    cost_price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Cost per unit")
    selling_price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Selling price per unit")
    warehouse = models.CharField(max_length=100, blank=True, default="Main Store")

    class Meta:
        verbose_name_plural = "Inventories"
        unique_together = ('medicine', 'lot_number') # Ensures one entry per batch of a medicine

    def __str__(self):
        return f"{self.medicine.name} (Batch: {self.lot_number}) - Qty: {self.quantity}"

    @property
    def is_expired(self):
        from django.utils import timezone
        return self.expiry_date < timezone.now().date()
