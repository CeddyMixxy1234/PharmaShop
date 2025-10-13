from django.db import models
from django.contrib.auth import get_user_model
from apps.medicines.models import Medicine
from apps.inventory.models import Inventory
from django.utils import timezone

User = get_user_model()

class Sale(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ('CASH', 'Cash'),
        ('MOMO', 'Mobile Money'),
        ('CARD', 'Card'),
        ('OTHER', 'Other'),
    ]

    invoice_number = models.CharField(max_length=50, unique=True, blank=True, null=True)
    date = models.DateTimeField(auto_now_add=True)
    sold_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='CASH')

    class Meta:
        ordering = ['-date']

    def __str__(self):
        # Ensure self.date is not None before calling strftime
        date_str = self.date.strftime('%Y-%m-%d %H:%M') if self.date else "N/A"
        return f"Sale {self.invoice_number} - {date_str}"

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            # Generate a simple invoice number (can be made more robust)
            today_str = self.date.strftime('%Y%m%d') if self.date else timezone.now().strftime('%Y%m%d')
            last_sale = Sale.objects.filter(invoice_number__startswith=f'INV-{today_str}').order_by('-invoice_number').first()
            if last_sale:
                last_num = int(last_sale.invoice_number.split('-')[-1])
                new_num = last_num + 1
            else:
                new_num = 1
            self.invoice_number = f'INV-{today_str}-{new_num:04d}'
        super().save(*args, **kwargs)

class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    medicine = models.ForeignKey(Medicine, on_delete=models.PROTECT)
    # We link to Inventory to track which specific batch was sold
    batch = models.ForeignKey(Inventory, on_delete=models.PROTECT, null=True, blank=True, help_text="Specific batch sold")
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantity} x {self.medicine.name} in Sale {self.sale.invoice_number}"

    def save(self, *args, **kwargs):
        self.subtotal = self.quantity * self.unit_price
        super().save(*args, **kwargs)

    # This method would be called after a sale item is created/saved
    # to decrement stock. This logic will be handled in services.py for better separation.
