from fastapi import APIRouter, HTTPException, Query
import mysql.connector
from src.app.config import get_db_connection

router = APIRouter()


@router.get("/availability", tags=["Availability"])
async def check_availability(
        brand_name: str = Query(..., description="The brand name of the medicine"),
        dosage: str = Query(..., description="The dosage (e.g., '500mg')")
):
    """
    Checks the availability of a medicine with both medicine name and dosage.
    If the specific brand is out of stock, it recommends alternative brands for the same generic
    with the same dosage along with the price information.
    """
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        # Query the specific brand with the given dosage
        query = """
            SELECT inv.availability, inv.price, inv.stock,
                   b.id AS brand_id, b.name, b.dosage,
                   p.id AS product_id, p.name AS product_name
            FROM inventory inv
            JOIN brands b ON inv.brand_id = b.id
            JOIN products p ON b.product_id = p.id
            WHERE b.name = %s AND b.dosage = %s;
        """
        cursor.execute(query, (brand_name, dosage))
        record = cursor.fetchone()
        if not record:
            raise HTTPException(status_code=404, detail="Medicine not found with the given name and dosage.")

        # If the specific brand is in stock, return its details including price.
        if record["availability"].lower() == "in stock":
            return {
                "brand_name": record["name"],
                "product_name": record["product_name"],
                "dosage": record["dosage"],
                "availability": record["availability"],
                "price": float(record["price"]),
                "stock": record["stock"]
            }
        else:
            # Specific brand is out of stock.
            product_id = record["product_id"]
            # Query alternative brands for the same generic product and dosage that are in stock.
            alt_query = """
                SELECT b.name, b.dosage, inv.availability, inv.stock, inv.price
                FROM inventory inv
                JOIN brands b ON inv.brand_id = b.id
                WHERE b.product_id = %s AND b.dosage = %s AND inv.availability = 'In Stock';
            """
            cursor.execute(alt_query, (product_id, dosage))
            alternatives = cursor.fetchall()
            if alternatives:
                # Remove the originally queried brand from alternatives.
                alternative_list = [alt for alt in alternatives if alt["name"].lower() != brand_name.lower()]
                if alternative_list:
                    alt_brand = alternative_list[0]
                    return {
                        "message": f"{brand_name} is out of stock. Alternative available: {alt_brand['name']} {alt_brand['dosage']} at rupees {float(alt_brand['price'])}."
                    }
            # No suitable alternative found.
            return {
                "message": f"{brand_name} is out of stock and no suitable alternative is available."
            }
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()
