from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Optional
import mysql.connector
from src.app.config import get_db_connection
from src.app.dependencies import get_current_user
from passlib.context import CryptContext

router = APIRouter()

# Create a CryptContext for handling password hashing.
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ------------------------------------------------------------------
# Models for Profile Management
# ------------------------------------------------------------------
class ProfileUpdateModel(BaseModel):
    name: Optional[str] = Field(None, description="User's new name")
    # Although our model field is still named delivery_address for convenience,
    # it will update the 'address' column in the customers table.
    delivery_address: Optional[str] = Field(None, description="Updated delivery address")
    email: Optional[str] = Field(None, description="Updated email address")


class PasswordUpdateModel(BaseModel):
    current_password: str = Field(..., description="Current password")
    new_password: str = Field(..., description="New secure password")


# ------------------------------------------------------------------
# GET /profile/me: Retrieve the current profile of the authenticated user.
# ------------------------------------------------------------------
@router.get("/me", tags=["Profile"])
async def get_profile(current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        # Join users and customers table. Adjust columns as needed.
        query = """
            SELECT u.email, u.created_at, c.name, c.address 
            FROM users u 
            JOIN customers c ON u.id = c.user_id 
            WHERE u.id = %s
        """
        cursor.execute(query, (current_user["id"],))
        profile = cursor.fetchone()
        if not profile:
            raise HTTPException(status_code=404, detail="Profile not found.")
        return profile
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()


# ------------------------------------------------------------------
# PATCH /profile: Update selected profile details.
# ------------------------------------------------------------------
@router.patch("/", tags=["Profile"])
async def update_profile(update: ProfileUpdateModel, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        update_fields = []
        update_values = []

        if update.name is not None:
            update_fields.append("name = %s")
            update_values.append(update.name)
        if update.delivery_address is not None:
            # Update the 'address' column in the customers table.
            update_fields.append("address = %s")
            update_values.append(update.delivery_address)
        if update.email is not None:
            update_fields.append("email = %s")
            update_values.append(update.email)

        if not update_fields:
            raise HTTPException(status_code=400, detail="No fields provided for update.")

        query = "UPDATE customers SET " + ", ".join(update_fields) + " WHERE user_id = %s"
        update_values.append(current_user["id"])
        cursor.execute(query, tuple(update_values))
        conn.commit()
        return {"message": "Profile updated successfully."}
    except mysql.connector.Error as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()


# ------------------------------------------------------------------
# PATCH /profile/password: Update a user's password.
# ------------------------------------------------------------------
@router.patch("/password", tags=["Profile"])
async def update_password(pwd_update: PasswordUpdateModel, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        # Fetch the current user's hashed password.
        # Use an alias to map 'hashed_password' to 'password' in the returned dictionary.
        query = "SELECT id, hashed_password as password FROM users WHERE id = %s"
        cursor.execute(query, (current_user["id"],))
        user_record = cursor.fetchone()
        if not user_record:
            raise HTTPException(status_code=404, detail="User not found.")

        stored_password_hash = user_record["password"]

        # Verify the provided current password.
        if not pwd_context.verify(pwd_update.current_password, stored_password_hash):
            raise HTTPException(status_code=400, detail="Current password is incorrect.")

        # Hash the new password.
        new_hashed_password = pwd_context.hash(pwd_update.new_password)

        # Update the user's password in the database.
        update_query = "UPDATE users SET hashed_password = %s WHERE id = %s"
        cursor.execute(update_query, (new_hashed_password, current_user["id"]))
        conn.commit()
        return {"message": "Password updated successfully."}
    except mysql.connector.Error as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()


# ------------------------------------------------------------------
# GET /profile/orders: Retrieve order history for the authenticated user.
# ------------------------------------------------------------------
@router.get("/orders", tags=["Profile"])
async def profile_orders(current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        # Fetch orders for the current customer without any filtering or sorting.
        query = """
            SELECT * FROM orders 
            WHERE customer_id = (SELECT id FROM customers WHERE user_id = %s)
        """
        cursor.execute(query, (current_user["id"],))
        orders = cursor.fetchall()
        return orders
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()
