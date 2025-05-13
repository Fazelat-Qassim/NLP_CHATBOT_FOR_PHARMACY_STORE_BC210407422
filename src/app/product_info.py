from fastapi import APIRouter, HTTPException
import mysql.connector
from src.app.config import get_db_connection

router = APIRouter()

@router.get("/product-uses/{product_name}", tags=["Product Info"])
async def product_uses(product_name: str):
    """
    Retrieve the uses of a product given its name.
    """
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        query = "SELECT uses FROM products WHERE name = %s"
        cursor.execute(query, (product_name.strip(),))
        result = cursor.fetchone()
        if not result:
            raise HTTPException(status_code=404, detail="Product not found")
        return {"product_name": product_name, "uses": result["uses"]}
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

@router.get("/product-side-effects/{product_name}", tags=["Product Info"])
async def product_side_effects(product_name: str):
    """
    Retrieve the side effects of a product given its name.
    """
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        query = "SELECT side_effects FROM products WHERE name = %s"
        cursor.execute(query, (product_name.strip(),))
        result = cursor.fetchone()
        if not result:
            raise HTTPException(status_code=404, detail="Product not found")
        return {"product_name": product_name, "side_effects": result["side_effects"]}
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()
