from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Optional
import mysql.connector
from decimal import Decimal
from src.app.config import get_db_connection
from src.app.dependencies import get_current_user

router = APIRouter()

# Module-level constant for the delivery charge.
DELIVERY_CHARGE = Decimal("150.0")

# ----------------------------
# Helper Functions
# ----------------------------
def reduce_inventory(cursor, brand_id: int, quantity: int):
    """Reduce inventory stock for a given brand."""
    query = "UPDATE inventory SET stock = stock - %s WHERE brand_id = %s"
    cursor.execute(query, (quantity, brand_id))


def restore_inventory(cursor, brand_id: int, quantity: int):
    """Restore inventory stock for a given brand."""
    query = "UPDATE inventory SET stock = stock + %s WHERE brand_id = %s"
    cursor.execute(query, (quantity, brand_id))


def get_customer_id(cursor, current_user: dict) -> int:
    """Retrieve the customer ID for the provided current_user."""
    query = "SELECT id FROM customers WHERE user_id = %s"
    cursor.execute(query, (current_user["id"],))
    customer = cursor.fetchone()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer record not found for the current user.")
    return customer[0] if not isinstance(customer, dict) else customer.get("id")


def get_pending_order(cursor, customer_id: int, order_id: int):
    """Ensure the order exists for this customer and is still pending."""
    query = "SELECT status FROM orders WHERE id = %s AND customer_id = %s"
    cursor.execute(query, (order_id, customer_id))
    order_row = cursor.fetchone()
    if not order_row:
        raise HTTPException(status_code=404, detail="Order not found.")
    status = order_row[0] if not isinstance(order_row, dict) else order_row.get("status")
    if status.lower() != "pending":
        raise HTTPException(status_code=400, detail="Only pending orders can be modified.")
    return order_row

# ----------------------------------------------------
# Models for Placing an Order
# ----------------------------------------------------
class OrderItemModel(BaseModel):
    medicine_name: str = Field(..., description="Name of the medicine (e.g., 'Panadol')")
    dosage: str = Field(..., description="Dosage of the medicine (e.g., '500mg')")
    quantity: int

class PlaceOrderModel(BaseModel):
    receiver_name: str = Field(..., description="Name of the recipient for delivery")
    use_default_delivery: bool = Field(
        ...,
        description="True to use default address and phone; False to provide custom details."
    )
    delivery_address: Optional[str] = Field(
        None,
        description="Custom delivery address if not using default."
    )
    phone_number: Optional[str] = Field(
        None,
        description="Custom phone number if not using default."
    )
    items: List[OrderItemModel]

# ----------------------------------------------------
# Models for Partial Update of Order Receiver Details (PATCH)
# ----------------------------------------------------
class OrderCustomerPatchModel(BaseModel):
    receiver_name: Optional[str] = Field(None, description="Updated receiver name")
    phone_number: Optional[str] = Field(None, description="Updated phone number")
    delivery_address: Optional[str] = Field(None, description="Updated delivery address")

# ----------------------------
# POST /order - Place Order Endpoint
# ----------------------------
@router.post("/order", tags=["Orders"])
async def place_order(order: PlaceOrderModel, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    total_order_price = Decimal("0.0")
    order_items_details = []
    try:
        customer_id = get_customer_id(cursor, current_user)

        # Fetch default delivery details.
        default_query = "SELECT address, phone FROM customers WHERE user_id = %s"
        cursor.execute(default_query, (current_user["id"],))
        customer_defaults = cursor.fetchone()
        if not customer_defaults:
            raise HTTPException(status_code=404, detail="Default customer details not found.")
        default_address, default_phone = (
            (customer_defaults[0], customer_defaults[1])
            if not isinstance(customer_defaults, dict)
            else (customer_defaults.get("address"), customer_defaults.get("phone"))
        )

        final_address = default_address if order.use_default_delivery else order.delivery_address
        final_phone = default_phone if order.use_default_delivery else order.phone_number
        if not final_address or not final_phone:
            raise HTTPException(
                status_code=400,
                detail="Custom delivery address and phone must be provided when not using default details."
            )

        # Process items and calculate total.
        for item in order.items:
            query = (
                "SELECT inv.price, inv.stock, b.id "
                "FROM inventory inv JOIN brands b ON inv.brand_id = b.id "
                "WHERE b.name = %s AND b.dosage = %s"
            )
            cursor.execute(query, (item.medicine_name.strip(), item.dosage.strip()))
            record = cursor.fetchone()
            if not record:
                raise HTTPException(
                    status_code=404,
                    detail=f"Medicine '{item.medicine_name} {item.dosage}' not found."
                )
            unit_price, available_stock, brand_id = record
            unit_price = Decimal(str(unit_price))
            if item.quantity > available_stock:
                raise HTTPException(
                    status_code=400,
                    detail=f"Only {available_stock} available for {item.medicine_name} {item.dosage}."
                )
            total_order_price += unit_price * item.quantity
            order_items_details.append({"brand_id": brand_id, "quantity": item.quantity})

        final_amount = total_order_price + DELIVERY_CHARGE

        # Insert order and items.
        order_insert = (
            "INSERT INTO orders (customer_id, delivery_address, phone_number, delivery_charges, "
            "total_price, status, receiver_name) VALUES (%s, %s, %s, %s, %s, %s, %s)"
        )
        cursor.execute(order_insert, (
            customer_id, final_address, final_phone,
            DELIVERY_CHARGE, final_amount, "pending", order.receiver_name
        ))
        conn.commit()
        order_id = cursor.lastrowid

        item_insert = "INSERT INTO order_items (order_id, brand_id, quantity) VALUES (%s, %s, %s)"
        for det in order_items_details:
            cursor.execute(item_insert, (order_id, det["brand_id"], det["quantity"]))
            reduce_inventory(cursor, det["brand_id"], det["quantity"])  # reduce stock
        conn.commit()

        return {
            "message": "Your order has been placed successfully.",
            "order_id": order_id,
            "total_payment": str(final_amount),
            "delivery_address": final_address,
            "phone_number": final_phone
        }
    except mysql.connector.Error as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

# ----------------------------
# GET /order/{order_id} - Track Order Endpoint
# ----------------------------
@router.get("/order/{order_id}", tags=["Orders"])
async def track_order(order_id: int, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        customer_id = get_customer_id(cursor, current_user)
        cursor.execute(
            "SELECT * FROM orders WHERE id = %s AND customer_id = %s",
            (order_id, customer_id)
        )
        order = cursor.fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found or not authorized.")
        cursor.execute(
            "SELECT oi.quantity, b.name AS medicine_name, b.dosage "
            "FROM order_items oi JOIN brands b ON oi.brand_id = b.id "
            "WHERE oi.order_id = %s",
            (order_id,)
        )
        order_items = cursor.fetchall()
        order["items"] = order_items
        return order
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

# ----------------------------
# DELETE /order/{order_id} - Cancel Order Endpoint (with Stock Restoration)
# ----------------------------
@router.delete("/order/{order_id}", tags=["Orders"])
async def cancel_order(order_id: int, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        customer_id = get_customer_id(cursor, current_user)
        get_pending_order(cursor, customer_id, order_id)
        cursor.execute("SELECT brand_id, quantity FROM order_items WHERE order_id = %s", (order_id,))
        items = cursor.fetchall()
        for brand_id, qty in items:
            restore_inventory(cursor, brand_id, qty)
        cursor.execute("UPDATE orders SET status = 'cancelled' WHERE id = %s", (order_id,))
        conn.commit()
        return {"message": "Order cancelled successfully."}
    except mysql.connector.Error as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

# ----------------------------
# PATCH /order/{order_id}/customer - Partial Update for Order Receiver Details Only
# ----------------------------
@router.patch("/order/{order_id}/customer", tags=["Orders"])
async def patch_customer_details(
    order_id: int,
    cust_update: OrderCustomerPatchModel,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        customer_id = get_customer_id(cursor, current_user)
        get_pending_order(cursor, customer_id, order_id)
        update_fields = []
        update_values = []
        if cust_update.receiver_name is not None:
            update_fields.append("receiver_name = %s")
            update_values.append(cust_update.receiver_name)
        if cust_update.phone_number is not None:
            update_fields.append("phone_number = %s")
            update_values.append(cust_update.phone_number)
        if cust_update.delivery_address is not None:
            update_fields.append("delivery_address = %s")
            update_values.append(cust_update.delivery_address)
        if not update_fields:
            raise HTTPException(status_code=400, detail="No fields provided for update.")
        update_query = (
            "UPDATE orders SET " + ", ".join(update_fields) + " WHERE id = %s AND customer_id = %s"
        )
        update_values.extend([order_id, customer_id])
        cursor.execute(update_query, tuple(update_values))
        conn.commit()
        return {"message": "Order receiver details updated successfully."}
    except mysql.connector.Error as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()
