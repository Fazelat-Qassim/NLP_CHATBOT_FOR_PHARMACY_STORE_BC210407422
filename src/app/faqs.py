from fastapi import APIRouter, HTTPException, Query
import mysql.connector
from src.app.config import get_db_connection

router = APIRouter()

@router.get("/faqs", tags=["FAQs"])
async def get_faqs(topic: str = Query(None, description="Optional topic to filter FAQ by")):
    """
    Retrieve FAQs. If the 'topic' query parameter is provided,
    it returns an FAQ whose question matches the topic.
    Otherwise, it returns all FAQs.
    """
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        if topic:
            # Here we assume that our question contains relevant keywords.
            # Modify the LIKE pattern according to your schema and desired matching.
            query = "SELECT id, question, answer FROM faqs WHERE question LIKE %s"
            keyword = "%" + topic + "%"
            cursor.execute(query, (keyword,))
            faq = cursor.fetchone()  # Return one matching FAQ
            if not faq:
                raise HTTPException(status_code=404, detail="No FAQ found for the given topic")
            return {"faq": faq}
        else:
            # Return all FAQs for the webpage or general inquiry.
            query = "SELECT id, question, answer FROM faqs ORDER BY id ASC"
            cursor.execute(query)
            faqs = cursor.fetchall()
            if not faqs:
                raise HTTPException(status_code=404, detail="No FAQs found.")
            return {"faqs": faqs}
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()
