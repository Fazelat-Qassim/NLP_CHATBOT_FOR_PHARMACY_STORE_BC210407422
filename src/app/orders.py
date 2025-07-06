from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Tuple
import mysql.connector
from decimal import Decimal
from src.app.config import get_db_connection

# Initialize FastAPI router for order-related endpoints
router = APIRouter(tags=["Orders"])

# ----------------------------------------------------------------
# Module‐level constants
# ----------------------------------------------------------------
# Flat delivery charge applied to all orders
DELIVERY_CHARGE = Decimal("150.0")

# ----------------------------------------------------------------
# Shared helper functions
# ----------------------------------------------------------------
def reduce_inventory(cursor, brand_id: int, quantity: int):
    """
    Reduce stock for a given brand_id by quantity.
    """
    cursor.execute(
        "UPDATE inventory SET stock = stock - %s WHERE brand_id = %s",
        (quantity, brand_id),
    )


def restore_inventory(cursor, brand_id: int, quantity: int):
    """
    Restore stock for a given brand_id by quantity.
    """
    cursor.execute(
        "UPDATE inventory SET stock = stock + %s WHERE brand_id = %s",
        (quantity, brand_id),
    )


def get_brand(cursor, name: str, dosage: str) -> Tuple[Decimal, int, int]:
    """
    Look up a medicine by name and dosage.
    Returns unit_price, available_stock, brand_id.
    Raises 404 HTTPException if not found.
    """
    cursor.execute(
        """
        SELECT inv.price, inv.stock, b.id
          FROM inventory inv
          JOIN brands    b ON inv.brand_id = b.id
         WHERE b.name   = %s
           AND b.dosage = %s
        """,
        (name.strip(), dosage.strip()),
    )
    rec = cursor.fetchone()
    if not rec:
        raise HTTPException(status_code=404, detail=f"Medicine '{name} {dosage}' not found.")
    price, stock, brand_id = rec
    return Decimal(str(price)), stock, brand_id

# ----------------------------------------------------------------
# Pydantic data models
# ----------------------------------------------------------------
class OrderItemModel(BaseModel):
    """
    Represents a single order line item with medicine details.
    """
    medicine_name: str = Field(..., description="Name of the medicine")
    dosage: str         = Field(..., description="Medicine dosage, e.g., '500mg'")
    quantity: int       = Field(..., gt=0, description="Quantity requested")

class PlaceOrderModel(BaseModel):
    """
    Payload for creating an order, including customer, delivery, and items.
    """
    customer_id: int
    receiver_name: str
    use_default_delivery: bool
    delivery_address: Optional[str]
    phone_number: Optional[str]
    items: List[OrderItemModel]

class DeliveryDetailsModel(BaseModel):
    """
    Payload for updating delivery information after order creation.
    """
    receiver_name: str
    delivery_address: str
    phone_number: str

# ----------------------------------------------------------------
# Endpoint: Create Order
# ----------------------------------------------------------------
@router.post("/order", tags=["Orders"])
async def create_order(order: PlaceOrderModel):
    """
    Create a new order with items and delivery details.
    Performs stock verification, inserts order and items, updates inventory.
    """
    # Ensure at least one item is present
    if not order.items:
        raise HTTPException(status_code=400, detail="Order must contain at least one item.")

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Fetch customer's default delivery info
        cursor.execute(
            "SELECT address, phone FROM customers WHERE id = %s",
            (order.customer_id,)
        )
        cust = cursor.fetchone()
        if not cust:
            raise HTTPException(status_code=404, detail="Customer not found.")
        default_address, default_phone = cust

        # Determine final delivery fields
        final_address = default_address if order.use_default_delivery else order.delivery_address
        final_phone   = default_phone   if order.use_default_delivery else order.phone_number
        if not final_address or not final_phone:
            raise HTTPException(status_code=400, detail="Delivery address and phone must be provided.")

        # Verify stock availability for each item
        shortages = []
        for itm in order.items:
            _, stock, _ = get_brand(cursor, itm.medicine_name, itm.dosage)
            if itm.quantity > stock:
                shortages.append({
                    "medicine_name": itm.medicine_name,
                    "dosage": itm.dosage,
                    "requested": itm.quantity,
                    "available": stock
                })
        if shortages:
            # Build error detail for insufficient stock
            detail = ", ".join(
                f"{s['medicine_name']} {s['dosage']}: requested {s['requested']}, available {s['available']}"
                for s in shortages
            )
            raise HTTPException(status_code=400, detail=f"Insufficient stock: {detail}")

        # Calculate order total and prepare inserts
        total = Decimal(0)
        inserts = []
        for itm in order.items:
            price, _, brand_id = get_brand(cursor, itm.medicine_name, itm.dosage)
            total += price * itm.quantity
            inserts.append((brand_id, itm.quantity))

        total_payment = total + DELIVERY_CHARGE

        # Insert order master record
        cursor.execute(
            """
            INSERT INTO orders
              (customer_id, delivery_address, phone_number,
               delivery_charges, total_price, status, receiver_name)
            VALUES (%s, %s, %s, %s, %s, 'Pending', %s)
            """,
            (
                order.customer_id,
                final_address,
                final_phone,
                DELIVERY_CHARGE,
                total_payment,
                order.receiver_name
            )
        )
        order_id = cursor.lastrowid

        # Insert each order item and decrement stock
        for brand_id, qty in inserts:
            cursor.execute(
                "INSERT INTO order_items (order_id, brand_id, quantity) VALUES (%s, %s, %s)",
                (order_id, brand_id, qty)
            )
            reduce_inventory(cursor, brand_id, qty)

        conn.commit()
        return {"order_id": order_id, "total_payment": str(total_payment)}

    except mysql.connector.Error as e:
        # Roll back on DB errors
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        # Ensure resources are closed
        cursor.close()
        conn.close()

# ----------------------------------------------------------------
# Endpoint: Track Order
# ----------------------------------------------------------------
@router.get("/order/{order_id}", tags=["Orders"])
async def track_order(order_id: int):
    """
    Retrieve order status, total price, and delivery info by order ID.
    """
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT status, total_price, delivery_address, phone_number, receiver_name"
            " FROM orders WHERE id = %s",
            (order_id,)
        )
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Order not found.")
        return {
            "order_id": order_id,
            "status": row['status'],
            "total_price": str(row['total_price']),
            "delivery": {
                "receiver_name": row['receiver_name'],
                "delivery_address": row['delivery_address'],
                "phone_number": row['phone_number']
            }
        }
    finally:
        cursor.close()
        conn.close()

# ----------------------------------------------------------------
# Endpoint: Update Delivery Details
# ----------------------------------------------------------------
@router.patch("/order/{order_id}/delivery", tags=["Orders"])
async def update_delivery(order_id: int, details: DeliveryDetailsModel):
    """
    Update the receiver name, address, and phone for an existing order.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Ensure order exists
        cursor.execute("SELECT id FROM orders WHERE id = %s", (order_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Order not found.")

        # Perform update
        cursor.execute(
            """
            UPDATE orders
               SET receiver_name    = %s,
                   delivery_address = %s,
                   phone_number     = %s
             WHERE id = %s
            """,
            (
                details.receiver_name,
                details.delivery_address,
                details.phone_number,
                order_id
            )
        )
        conn.commit()
        return {"message": "Delivery details updated.", "order_id": order_id}

    except mysql.connector.Error as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        conn.close()

# ----------------------------------------------------------------
# Endpoint: Cancel Order
# ----------------------------------------------------------------
@router.delete("/order/{order_id}", tags=["Orders"])
async def cancel_order(order_id: int):
    """
    Cancel an order and restore inventory for its items.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Fetch all items for this order and restore stock
        cursor.execute(
            "SELECT brand_id, quantity FROM order_items WHERE order_id = %s",
            (order_id,)
        )
        for brand_id, qty in cursor.fetchall():
            restore_inventory(cursor, brand_id, qty)

        # Mark order as cancelled
        cursor.execute(
            "UPDATE orders SET status='Cancelled' WHERE id = %s",
            (order_id,)
        )
        conn.commit()
        return {"message": "Order cancelled."}

    finally:
        cursor.close()
        conn.close()
