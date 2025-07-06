from fastapi import APIRouter, Request, HTTPException
from pydantic import ValidationError

# Order handlers and models
from src.app.orders import (
    create_order,
    track_order,
    cancel_order,
    update_delivery,
    PlaceOrderModel,
    OrderItemModel,
    DeliveryDetailsModel,
)

# Product‐info handlers
from src.app.product_info import product_uses, product_side_effects

# Availability handler
from src.app.availability import check_availability

# Single‐FAQ lookup
from src.app.faqs import get_faqs

router = APIRouter(tags=["Dialogflow"])

@router.post("/webhook")
async def dialogflow_webhook(request: Request):
    """
    Dialogflow ES webhook entrypoint.
    Routes intents to appropriate handlers and returns fulfillmentText.
    """
    body   = await request.json()
    qr     = body.get("queryResult", {}) or {}
    intent = qr.get("intent", {}).get("displayName", "")
    params = qr.get("parameters", {}) or {}

    try:
        # ─── One‐Shot Order Placement ─────────────────────────────────
        if intent == "ProvideDeliveryDetails":
            # Build list of OrderItemModel from context parameters
            raw_items = qr.get("parameters", {}).get("items", []) or []
            items = [
                OrderItemModel(
                    medicine_name=itm["medicine_name"],
                    dosage=itm["dosage"],
                    quantity=int(itm["quantity"]),
                )
                for itm in raw_items
            ]
            # Create payload including delivery details
            payload = PlaceOrderModel(
                customer_id=int(params.get("customer_id", 0)),
                receiver_name=params.get("receiver_name", ""),
                use_default_delivery=params.get("use_default_delivery", False),
                delivery_address=params.get("delivery_address"),
                phone_number=params.get("phone_number"),
                items=items,
            )
            # Call create_order to finalize
            res = await create_order(payload)
            reply = f"🎉 Order placed! ID {res['order_id']}, total Rs {res['total_payment']}"

        # ─── Order: Track ───────────────────────────────────────────
        elif intent == "TrackOrder":
            order_id = int(params["order_id"])
            status   = await track_order(order_id)
            reply = (
                f"📦 Order {order_id} is {status['status']}, total Rs {status['total_price']}"
            )

        # ─── Order: Cancel ──────────────────────────────────────────
        elif intent == "CancelOrder":
            order_id = int(params["order_id"])
            await cancel_order(order_id)
            reply = f"❌ Order {order_id} cancelled."

        # ─── Order: Update Delivery ─────────────────────────────────
        elif intent == "UpdateDeliveryDetails":
            order_id = int(params["order_id"])
            details = DeliveryDetailsModel(
                receiver_name=params.get("receiver_name"),
                delivery_address=params.get("delivery_address"),
                phone_number=params.get("phone_number"),
            )
            await update_delivery(order_id, details)
            reply = f"✅ Delivery details updated for order {order_id}."

        # ─── Product‐Info: Uses ─────────────────────────────────────
        elif intent == "ProductUses":
            name = params.get("product_name", "").strip()
            info = await product_uses(name)
            reply = f"📝 Uses of *{name}*: {info['uses']}"

        # ─── Product‐Info: Side Effects ─────────────────────────────
        elif intent == "ProductSideEffects":
            name = params.get("product_name", "").strip()
            info = await product_side_effects(name)
            reply = f"⚠️ Side effects of *{name}*: {info['side_effects']}"

        # ─── Availability ───────────────────────────────────────────
        elif intent == "CheckAvailability":
            brand_name = params.get("brand_name", "").strip()
            dosage     = params.get("dosage", "").strip()
            info       = await check_availability(brand_name, dosage)
            if "message" in info:
                reply = info["message"]
            else:
                reply = (
                    f"✅ {info['brand_name']} ({info['dosage']}) "
                    f"is {info['availability']} at Rs {info['price']}, "
                    f"stock: {info['stock']}"
                )

        # ─── FAQ ───────────────────────────────────────────────────
        elif intent == "GetFAQ":
            topic = params.get("topic", "").strip()
            if not topic:
                raise HTTPException(status_code=400, detail="Please provide a topic for FAQs.")
            result = await get_faqs(topic)
            faq = result["faq"]
            reply = f"❓ *{faq['question']}*\n{faq['answer']}"

        # ─── Fallback ───────────────────────────────────────────────
        else:
            reply = qr.get("fulfillmentText") or "Sorry, I didn’t understand that."

    except HTTPException as e:
        reply = f"⚠️ {e.detail}"
    except ValidationError as e:
        reply = f"⚠️ Invalid input: {e}"
    except Exception:
        reply = "😞 Oops, something went wrong on our end."

    return {"fulfillmentText": reply}
