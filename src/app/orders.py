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
    """Retrieve the customer ID for the provided current_user.
    This function handles both tuple and dictionary responses.
    """
    query = "SELECT id FROM customers WHERE user_id = %s"
    cursor.execute(query, (current_user["id"],))
    customer = cursor.fetchone()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer record not found for the current user.")
    if isinstance(customer, dict):
        return customer.get("id")
    else:
        return customer[0]

def get_pending_order(cursor, customer_id: int, order_id: int):
    """Ensure the order exists for this customer and is still pending."""
    query = "SELECT status FROM orders WHERE id = %s AND customer_id = %s"
    cursor.execute(query, (order_id, customer_id))
    order_row = cursor.fetchone()
    if not order_row:
        raise HTTPException(status_code=404, detail="Order not found.")
    # Handle both dict or tuple for order_row.
    status = order_row.get("status") if isinstance(order_row, dict) else order_row[0]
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

# Updated PlaceOrderModel to allow flexible delivery details.
class PlaceOrderModel(BaseModel):
    receiver_name: str = Field(..., description="Name of the recipient for delivery")
    use_default_delivery: bool = Field(
        ...,
        description="Set True to use your default delivery address and phone number (from your profile). "
                    "Set False to provide custom details for this order."
    )
    delivery_address: Optional[str] = Field(
        None,
        description="Custom delivery address. Required if use_default_delivery is False."
    )
    phone_number: Optional[str] = Field(
        None,
        description="Custom phone number for delivery. Required if use_default_delivery is False."
    )
    items: List[OrderItemModel]

# ----------------------------------------------------
# Models for Partial Update (PATCH) of Order Items
# ----------------------------------------------------
class OrderItemPatchModel(BaseModel):
    medicine_name: str = Field(..., description="Name of the medicine (e.g., 'Panadol')")
    dosage: str = Field(..., description="Dosage of the medicine (e.g., '500mg')")
    operation: str = Field(..., description="Operation type: 'add', 'update', or 'remove'")
    quantity: int = Field(0, description="Quantity for add or update (ignored for remove)")

class OrderPatchModel(BaseModel):
    items: List[OrderItemPatchModel] = Field(..., description="Modifications for order items")

# ----------------------------------------------------
# Model for Partial Update of Order Receiver Details (PATCH)
# ----------------------------------------------------
class OrderCustomerPatchModel(BaseModel):
    receiver_name: Optional[str] = Field(None, description="Updated receiver name")
    phone_number: Optional[str] = Field(None, description="Updated phone number")
    delivery_address: Optional[str] = Field(None, description="Updated delivery address")

# ----------------------------
# POST /order - Place Order Endpoint (with Stock Reduction)
# ----------------------------
@router.post("/order", tags=["Orders"])
async def place_order(order: PlaceOrderModel, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    total_order_price = Decimal("0.0")
    order_items_details = []  # Collects details for each order item
    try:
        customer_id = get_customer_id(cursor, current_user)

        # Fetch default delivery details from the customers table.
        default_query = "SELECT address, phone FROM customers WHERE user_id = %s"
        cursor.execute(default_query, (current_user["id"],))
        customer_defaults = cursor.fetchone()
        if not customer_defaults:
            raise HTTPException(status_code=404, detail="Default customer details not found.")
        # Handle both tuple and dict responses.
        if isinstance(customer_defaults, dict):
            default_address = customer_defaults.get("address")
            default_phone = customer_defaults.get("phone")
        else:
            default_address = customer_defaults[0]
            default_phone = customer_defaults[1]

        # Determine whether to use default or custom delivery details.
        if order.use_default_delivery:
            final_address = default_address
            final_phone = default_phone
        else:
            if not order.delivery_address or not order.phone_number:
                raise HTTPException(
                    status_code=400,
                    detail="Custom delivery address and phone number must be provided when not using default details."
                )
            final_address = order.delivery_address
            final_phone = order.phone_number

        # Process each ordered item.
        for item in order.items:
            query = """
            SELECT inv.price, inv.stock, b.id AS brand_id
            FROM inventory inv
            JOIN brands b ON inv.brand_id = b.id
            WHERE b.name = %s AND b.dosage = %s;
            """
            cursor.execute(query, (item.medicine_name.strip(), item.dosage.strip()))
            record = cursor.fetchone()
            if not record:
                raise HTTPException(status_code=404, detail=f"Medicine '{item.medicine_name} {item.dosage}' not found.")
            unit_price = Decimal(str(record[0]))
            available_stock = record[1]
            brand_id = record[2]
            if item.quantity > available_stock:
                raise HTTPException(
                    status_code=400,
                    detail=f"Only {available_stock} available for {item.medicine_name} {item.dosage}."
                )
            total_order_price += unit_price * item.quantity
            order_items_details.append({"brand_id": brand_id, "quantity": item.quantity})
        final_amount = total_order_price + DELIVERY_CHARGE

        # Insert the order with an immutable snapshot of receiver details.
        order_insert_query = """
            INSERT INTO orders (customer_id, delivery_address, phone_number, delivery_charges, total_price, status, receiver_name)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(order_insert_query, (
            customer_id,
            final_address,
            final_phone,
            DELIVERY_CHARGE,
            final_amount,
            "pending",
            order.receiver_name
        ))
        conn.commit()
        order_id = cursor.lastrowid

        # Insert each order item and reduce inventory stock.
        order_item_insert_query = "INSERT INTO order_items (order_id, brand_id, quantity) VALUES (%s, %s, %s)"
        for detail in order_items_details:
            cursor.execute(order_item_insert_query, (order_id, detail["brand_id"], detail["quantity"]))
            reduce_inventory(cursor, detail["brand_id"], detail["quantity"])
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
    # Use a dictionary cursor to receive rows as dictionaries.
    cursor = conn.cursor(dictionary=True)
    try:
        customer_id = get_customer_id(cursor, current_user)
        query_order = "SELECT * FROM orders WHERE id = %s AND customer_id = %s"
        cursor.execute(query_order, (order_id, customer_id))
        order = cursor.fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found or not authorized to view this order.")
        query_items = """
            SELECT oi.quantity, b.name AS medicine_name, b.dosage
            FROM order_items oi
            JOIN brands b ON oi.brand_id = b.id
            WHERE oi.order_id = %s
        """
        cursor.execute(query_items, (order_id,))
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
        fetch_items_query = "SELECT brand_id, quantity FROM order_items WHERE order_id = %s"
        cursor.execute(fetch_items_query, (order_id,))
        items = cursor.fetchall()
        for item in items:
            restore_inventory(cursor, item[0], item[1])
        update_order_query = "UPDATE orders SET status = 'cancelled' WHERE id = %s"
        cursor.execute(update_order_query, (order_id,))
        conn.commit()
        return {"message": "Order cancelled successfully."}
    except mysql.connector.Error as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

# ----------------------------
# PATCH /order/{order_id} - Partial Update for Order Items Only
# (This endpoint does NOT update delivery details or receiver name.)
# ----------------------------
@router.patch("/order/{order_id}", tags=["Orders"])
async def patch_order(order_id: int, order_patch: OrderPatchModel, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        customer_id = get_customer_id(cursor, current_user)
        get_pending_order(cursor, customer_id, order_id)
        for patch_item in order_patch.items:
            select_item_query = """
            SELECT oi.quantity, b.id, inv.stock, inv.price
            FROM order_items oi
            JOIN brands b ON oi.brand_id = b.id
            JOIN inventory inv ON inv.brand_id = b.id
            WHERE oi.order_id = %s AND b.name = %s AND b.dosage = %s
            """
            cursor.execute(select_item_query, (
                order_id,
                patch_item.medicine_name.strip(),
                patch_item.dosage.strip()
            ))
            result = cursor.fetchone()
            op = patch_item.operation.lower()
            if op == "add":
                if result:
                    current_qty = result[0]
                    brand_id = result[1]
                    available_stock = result[2]
                    if patch_item.quantity > available_stock:
                        raise HTTPException(
                            status_code=400,
                            detail=f"Only {available_stock} additional unit(s) available for {patch_item.medicine_name} {patch_item.dosage}."
                        )
                    new_qty = current_qty + patch_item.quantity
                    update_item_query = "UPDATE order_items SET quantity = %s WHERE order_id = %s AND brand_id = %s"
                    cursor.execute(update_item_query, (new_qty, order_id, brand_id))
                    reduce_inventory(cursor, brand_id, patch_item.quantity)
                else:
                    get_brand_query = """
                    SELECT b.id, inv.stock, inv.price
                    FROM brands b
                    JOIN inventory inv ON inv.brand_id = b.id
                    WHERE b.name = %s AND b.dosage = %s
                    """
                    cursor.execute(get_brand_query, (patch_item.medicine_name.strip(), patch_item.dosage.strip()))
                    brand_info = cursor.fetchone()
                    if not brand_info:
                        raise HTTPException(status_code=404,
                                            detail=f"Medicine {patch_item.medicine_name} {patch_item.dosage} not found.")
                    brand_id = brand_info[0]
                    available_stock = brand_info[1]
                    if patch_item.quantity > available_stock:
                        raise HTTPException(
                            status_code=400,
                            detail=f"Only {available_stock} units available for {patch_item.medicine_name} {patch_item.dosage}."
                        )
                    insert_item_query = "INSERT INTO order_items (order_id, brand_id, quantity) VALUES (%s, %s, %s)"
                    cursor.execute(insert_item_query, (order_id, brand_id, patch_item.quantity))
                    reduce_inventory(cursor, brand_id, patch_item.quantity)
            elif op == "update":
                if not result:
                    raise HTTPException(
                        status_code=404,
                        detail=f"Cannot update: {patch_item.medicine_name} {patch_item.dosage} is not in the order."
                    )
                current_qty = result[0]
                brand_id = result[1]
                available_stock = result[2]
                new_qty = patch_item.quantity
                delta = new_qty - current_qty
                if delta > 0:
                    if delta > available_stock:
                        raise HTTPException(
                            status_code=400,
                            detail=f"Only {available_stock} additional unit(s) available for {patch_item.medicine_name} {patch_item.dosage}."
                        )
                    reduce_inventory(cursor, brand_id, delta)
                elif delta < 0:
                    restore_inventory(cursor, brand_id, -delta)
                update_item_query = "UPDATE order_items SET quantity = %s WHERE order_id = %s AND brand_id = %s"
                cursor.execute(update_item_query, (new_qty, order_id, brand_id))
            elif op == "remove":
                if result:
                    current_qty = result[0]
                    brand_id = result[1]
                    restore_inventory(cursor, brand_id, current_qty)
                    delete_item_query = "DELETE FROM order_items WHERE order_id = %s AND brand_id = %s"
                    cursor.execute(delete_item_query, (order_id, brand_id))
                else:
                    continue
            else:
                raise HTTPException(status_code=400,
                                    detail=f"Invalid operation '{patch_item.operation}'. Use 'add', 'update', or 'remove'.")
        total_query = """
        SELECT SUM(oi.quantity * inv.price) AS subtotal
        FROM order_items oi
        JOIN brands b ON oi.brand_id = b.id
        JOIN inventory inv ON inv.brand_id = b.id
        WHERE oi.order_id = %s
        """
        cursor.execute(total_query, (order_id,))
        result = cursor.fetchone()
        subtotal = result[0] if result[0] else Decimal("0.0")
        final_amount = subtotal + DELIVERY_CHARGE
        update_total_query = "UPDATE orders SET total_price = %s WHERE id = %s"
        cursor.execute(update_total_query, (final_amount, order_id))
        conn.commit()
        return {
            "message": "Order items updated successfully.",
            "new_total_price": str(final_amount)
        }
    except mysql.connector.Error as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

# ----------------------------
# PATCH /order/{order_id}/customer - Partial Update for Order Receiver Details Only
# (Allows customer to update one or more of: receiver_name, phone_number, delivery_address)
# ----------------------------
@router.patch("/order/{order_id}/customer", tags=["Orders"])
async def patch_customer_details(order_id: int, cust_update: OrderCustomerPatchModel,
                                 current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        customer_id = get_customer_id(cursor, current_user)
        get_pending_order(cursor, customer_id, order_id)
        # Dynamically build update query fields.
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
        update_query = "UPDATE orders SET " + ", ".join(update_fields) + " WHERE id = %s AND customer_id = %s"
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
