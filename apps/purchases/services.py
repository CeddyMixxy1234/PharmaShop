from django.db import transaction
from django.db.models import F
from .models import Purchase, PurchaseItem
from apps.inventory.models import Inventory

@transaction.atomic
def create_purchase(supplier, invoice_number, received_by, notes, items_data):
    """
    Creates a new purchase and its associated items, and updates inventory.

    Args:
        supplier (Supplier): The supplier for this purchase.
        invoice_number (str): The invoice number from the supplier.
        received_by (User): The user who recorded the purchase.
        notes (str): Any notes for the purchase.
        items_data (list): A list of dictionaries, each containing item details.

    Returns:
        Purchase: The created Purchase object.
    """
    # Create the main Purchase record
    purchase = Purchase.objects.create(
        supplier=supplier,
        invoice_number=invoice_number,
        purchase_date=timezone.now(),
        received_by=received_by,
        notes=notes,
        total_amount=0 # Initialize total amount
    )

    total_purchase_amount = 0

    for item_data in items_data:
        medicine_id = item_data['medicine_id']
        quantity = item_data['quantity']
        cost_price = item_data['cost_price']
        selling_price = item_data.get('selling_price')
        lot_number = item_data['lot_number']
        expiry_date = item_data['expiry_date']

        # Create the PurchaseItem
        purchase_item = PurchaseItem.objects.create(
            purchase=purchase,
            medicine_id=medicine_id,
            lot_number=lot_number,
            expiry_date=expiry_date,
            quantity=quantity,
            cost_price=cost_price,
            selling_price=selling_price,
            subtotal=quantity * cost_price
        )

        # Update or create the inventory item
        inventory_item, created = Inventory.objects.get_or_create(
            medicine_id=medicine_id,
            lot_number=lot_number,
            defaults={
                'expiry_date': expiry_date,
                'quantity': quantity,
                'cost_price': cost_price,
                'selling_price': selling_price if selling_price else cost_price * 1.2, # Default 20% markup
            }
        )

        if not created:
            # If the batch already exists, update its quantity and prices
            inventory_item.quantity = F('quantity') + quantity
            inventory_item.cost_price = cost_price
            if selling_price:
                inventory_item.selling_price = selling_price
            inventory_item.expiry_date = expiry_date # Update expiry in case it changed
            inventory_item.save()

        total_purchase_amount += purchase_item.subtotal

    # Update the total amount for the purchase
    purchase.total_amount = total_purchase_amount
    purchase.save()

    return purchase
