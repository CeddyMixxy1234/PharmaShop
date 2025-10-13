from django.db import transaction
from django.db.models import F
from django.core.exceptions import ValidationError
from django.utils import timezone # ADDED THIS IMPORT

from .models import Sale, SaleItem
from apps.inventory.models import Inventory

def create_sale(sold_by, payment_method, items_data):
    """
    Creates a new sale and its associated sale items, decrementing inventory.

    Args:
        sold_by (User): The user who made the sale.
        payment_method (str): The payment method used (e.g., 'CASH', 'MOMO').
        items_data (list): A list of dictionaries, each containing:
            - 'medicine_id' (int): The ID of the Medicine.
            - 'quantity' (Decimal): The quantity sold.
            - 'unit_price' (Decimal): The selling price per unit.
            - 'batch_id' (int, optional): The ID of the specific Inventory batch sold.

    Returns:
        Sale: The created Sale object.

    Raises:
        ValidationError: If there is insufficient stock for any item.
    """
    with transaction.atomic():
        sale = Sale.objects.create(
            sold_by=sold_by,
            payment_method=payment_method,
            total_amount=0  # Will be updated after sale items are added
        )

        total_sale_amount = 0
        for item_data in items_data:
            medicine_id = item_data['medicine_id']
            quantity_sold = item_data['quantity']
            unit_price = item_data['unit_price']
            batch_id = item_data.get('batch_id')

            if batch_id:
                # If a specific batch is provided, use it
                inventory_item = Inventory.objects.select_for_update().get(id=batch_id, medicine_id=medicine_id)
                if inventory_item.quantity < quantity_sold:
                    raise ValidationError(f"Insufficient stock for {inventory_item.medicine.name} (Batch: {inventory_item.lot_number}). Available: {inventory_item.quantity}, Requested: {quantity_sold}")
                inventory_item.quantity = F('quantity') - quantity_sold
                inventory_item.save()
                inventory_item.refresh_from_db()
            else:
                # If no specific batch, use FIFO (First-In, First-Out) logic
                # Find available batches, ordered by expiry date (oldest first)
                available_batches = Inventory.objects.select_for_update().filter(
                    medicine_id=medicine_id, quantity__gt=0, expiry_date__gte=timezone.now().date()
                ).order_by('expiry_date')

                remaining_quantity_to_sell = quantity_sold
                sold_batches = []

                for batch in available_batches:
                    if remaining_quantity_to_sell <= 0:
                        break

                    qty_from_batch = min(remaining_quantity_to_sell, batch.quantity)

                    if qty_from_batch > 0:
                        batch.quantity = F('quantity') - qty_from_batch
                        batch.save()
                        batch.refresh_from_db()
                        sold_batches.append({'batch': batch, 'quantity': qty_from_batch})
                        remaining_quantity_to_sell -= qty_from_batch

                if remaining_quantity_to_sell > 0:
                    raise ValidationError(f"Insufficient stock for Medicine ID {medicine_id}. Available: {quantity_sold - remaining_quantity_to_sell}, Requested: {quantity_sold}")

                # Create SaleItem for each batch used
                for sold_batch_info in sold_batches:
                    SaleItem.objects.create(
                        sale=sale,
                        medicine_id=medicine_id,
                        batch=sold_batch_info['batch'],
                        quantity=sold_batch_info['quantity'],
                        unit_price=unit_price,
                        subtotal=sold_batch_info['quantity'] * unit_price
                    )
                    total_sale_amount += sold_batch_info['quantity'] * unit_price
                continue # Skip the single SaleItem creation below if FIFO was used

            # Create SaleItem for the current item (if not handled by FIFO logic)
            SaleItem.objects.create(
                sale=sale,
                medicine_id=medicine_id,
                batch=inventory_item if batch_id else None,
                quantity=quantity_sold,
                unit_price=unit_price,
                subtotal=quantity_sold * unit_price
            )
            total_sale_amount += quantity_sold * unit_price

        sale.total_amount = total_sale_amount
        sale.save()

    return sale
