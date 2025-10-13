from django.db import models

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name

class Manufacturer(models.Model):
    name = models.CharField(max_length=100, unique=True)
    contact_person = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)

    def __str__(self):
        return self.name

class Medicine(models.Model):
    FORM_CHOICES = [
        ('TABLET', 'Tablet'),
        ('SYRUP', 'Syrup'),
        ('CAPSULE', 'Capsule'),
        ('INJECTION', 'Injection'),
        ('OINTMENT', 'Ointment'),
        ('DROPS', 'Drops'),
        ('OTHER', 'Other'),
    ]

    name = models.CharField(max_length=100)
    generic_name = models.CharField(max_length=100, blank=True, null=True)
    brand = models.CharField(max_length=100)
    sku = models.CharField(max_length=50, unique=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='medicines')
    manufacturer = models.ForeignKey(Manufacturer, on_delete=models.SET_NULL, null=True, blank=True, related_name='medicines')
    dosage_strength = models.CharField(max_length=50)
    form = models.CharField(max_length=20, choices=FORM_CHOICES)
    pack_size = models.CharField(max_length=50)
    barcode = models.CharField(max_length=100, blank=True, null=True)
    reorder_level = models.PositiveIntegerField(default=0, help_text="Minimum stock level before reordering")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.brand}) - {self.dosage_strength}"
