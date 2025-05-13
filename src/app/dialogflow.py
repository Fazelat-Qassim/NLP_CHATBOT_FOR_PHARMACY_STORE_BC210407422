from fastapi import APIRouter, Request
import jwt
import re
from src.app.config import SECRET_KEY, ALGORITHM

# Import business logic functions.
from src.app.orders import (
    place_order as orders_place_order,
    track_order as orders_track_order,
    cancel_order as orders_cancel_order,
    patch_order as orders_patch_order,
    patch_customer_details as orders_patch_customer_details,
    PlaceOrderModel,
    OrderItemModel,
    OrderItemPatchModel,
    OrderPatchModel,
    OrderCustomerPatchModel
)
from src.app.availability import check_availability as avail_check_availability

# Import product info functions.
from src.app.product_info import product_uses as info_product_uses, product_side_effects as info_product_side_effects

# Import the FAQs endpoint function.
from src.app.faqs import get_faqs

router = APIRouter()


def normalize_dosage(raw_dosage: str) -> str:
    """
    Normalizes the dosage string so that there is a single space between the numeric value and 'mg'.
    Example: "500mg", "500  mg", or "500   mg" all become "500 mg".
    """
    normalized = re.sub(r"(\d+)\s*mg", r"\1 mg", raw_dosage, flags=re.IGNORECASE)
    return normalized.strip()


def normalize_field(value):
    """
    Ensure that the value is a string. If it's a list, join its elements.
    """
    if isinstance(value, list):
        return " ".join([str(item) for item in value])
    return str(value)


@router.post("/webhook", tags=["Dialogflow"])
async def dialogflow_webhook(request: Request):
    """
    Webhook endpoint for Dialogflow integration.
    Maps Dialogflow intents to backend endpoints while handling authentication
    via a JWT token provided in the request payload.
    """
    try:
        req = await request.json()
        intent = req.get("queryResult", {}).get("intent", {}).get("displayName", "")
        parameters = req.get("queryResult", {}).get("parameters", {})

        # Extract JWT token from Dialogflow payload (if provided).
        token = req.get("originalDetectIntentRequest", {}).get("payload", {}).get("token")
        current_user = None
        if token:
            try:
                payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
                current_user = {
                    "id": payload.get("id"),
                    "username": payload.get("sub"),
                    "email": payload.get("email")
                }
            except jwt.PyJWTError:
                return {"fulfillmentText": "Invalid authentication token provided. Please log in on our website."}

        # ----------------------------
        # Intent: PlaceOrder
        # ----------------------------
        if intent == "PlaceOrder":
            receiver_name = parameters.get("receiver_name", "Customer")
            use_default_delivery = parameters.get("use_default_delivery", True)
            delivery_address = parameters.get("delivery_address")
            phone_number = parameters.get("phone_number")
            medicine_name = parameters.get("medicine_name")
            dosage = parameters.get("dosage")
            quantity = parameters.get("quantity", 1)

            if not medicine_name or not dosage:
                return {"fulfillmentText": "Please provide both the medicine name and dosage for your order."}

            # Build the order payload.
            item = OrderItemModel(
                medicine_name=medicine_name.strip(),
                dosage=dosage.strip(),
                quantity=int(quantity)
            )
            order_payload = PlaceOrderModel(
                receiver_name=receiver_name,
                use_default_delivery=use_default_delivery,
                delivery_address=delivery_address,
                phone_number=phone_number,
                items=[item]
            )

            if not current_user:
                return {"fulfillmentText": "Authentication is required. Kindly log in via our website before placing an order."}

            order_response = await orders_place_order(order_payload, current_user=current_user)
            return {"fulfillmentText": (
                f"Order placed successfully! Your order id is {order_response.get('order_id')}, "
                f"and your total payable amount is {order_response.get('total_payment')} rupees."
            )}

        # ----------------------------
        # Intent: TrackOrder
        # ----------------------------
        elif intent == "TrackOrder":
            order_id = parameters.get("order_id")
            if not order_id:
                return {"fulfillmentText": "Please provide a valid order id to track your order."}
            if not current_user:
                return {"fulfillmentText": "Authentication is required to track an order. Please log in via our website."}
            order_info = await orders_track_order(int(order_id), current_user=current_user)
            status = order_info.get("status", "unknown")
            return {"fulfillmentText": f"Your order status is {status}."}

        # ----------------------------
        # Intent: CancelOrder
        # ----------------------------
        elif intent == "CancelOrder":
            order_id = parameters.get("order_id")
            if not order_id:
                return {"fulfillmentText": "Please provide a valid order id to cancel your order."}
            if not current_user:
                return {"fulfillmentText": "Authentication is required to cancel an order. Please log in via our website."}
            cancel_response = await orders_cancel_order(int(order_id), current_user=current_user)
            return {"fulfillmentText": cancel_response.get("message", "Your order has been cancelled successfully.")}

        # ----------------------------
        # Intent: ModifyOrderItems
        # ----------------------------
        elif intent == "ModifyOrderItems":
            order_id = parameters.get("order_id")
            operation = parameters.get("operation")
            medicine_name = parameters.get("medicine_name")
            dosage = parameters.get("dosage")
            quantity = parameters.get("quantity", 1)

            if not order_id or not operation or not medicine_name or not dosage:
                return {"fulfillmentText": "Please provide order id, medicine name, dosage, and operation (add, update, or remove) to modify your order."}

            # Build the patch payload.
            item_patch = OrderItemPatchModel(
                medicine_name=medicine_name.strip(),
                dosage=dosage.strip(),
                operation=operation.strip().lower(),
                quantity=int(quantity)
            )
            order_patch = OrderPatchModel(items=[item_patch])

            if not current_user:
                return {"fulfillmentText": "Authentication is required to modify your order. Please log in via our website."}

            patch_response = await orders_patch_order(int(order_id), order_patch, current_user=current_user)
            new_total = patch_response.get("new_total_price")
            return {"fulfillmentText": f"Order updated successfully! New total is {new_total} rupees."}

        # ----------------------------
        # Intent: UpdateDelivery
        # ----------------------------
        elif intent == "UpdateDelivery":
            order_id = parameters.get("order_id")
            # At least one field should be provided for update.
            delivery_address = parameters.get("delivery_address")
            phone_number = parameters.get("phone_number")
            receiver_name = parameters.get("receiver_name")

            if not order_id:
                return {"fulfillmentText": "Please provide a valid order id to update delivery details."}

            if not (delivery_address or phone_number or receiver_name):
                return {"fulfillmentText": "Please provide at least one detail to update: delivery address, phone number, or receiver name."}

            customer_patch = OrderCustomerPatchModel(
                receiver_name=receiver_name,
                delivery_address=delivery_address,
                phone_number=phone_number
            )

            if not current_user:
                return {"fulfillmentText": "Authentication is required to update delivery details. Please log in via our website."}

            update_response = await orders_patch_customer_details(int(order_id), customer_patch, current_user=current_user)
            return {"fulfillmentText": update_response.get("message", "Delivery details updated successfully.")}

        # ----------------------------
        # Intent: CheckAvailability
        # ----------------------------
        elif intent == "CheckAvailability":
            brand_name = parameters.get("brand_name")
            dosage_raw = parameters.get("dosage")
            if not brand_name or not dosage_raw:
                return {"fulfillmentText": "Please provide both the medicine name and dosage to check availability."}
            normalized_dosage = normalize_dosage(dosage_raw)
            availability_response = await avail_check_availability(brand_name=brand_name, dosage=normalized_dosage)
            if availability_response.get("availability", "").lower() == "in stock":
                return {"fulfillmentText": (
                    f"{brand_name} {normalized_dosage} is in stock at {availability_response.get('price')} rupees "
                    f"with {availability_response.get('stock')} units available."
                )}
            else:
                message = availability_response.get("message", f"{brand_name} {normalized_dosage} is currently not available in stock.")
                return {"fulfillmentText": message}

        # ----------------------------
        # Intent: ProductUses
        # ----------------------------
        elif intent == "ProductUses":
            product_name = parameters.get("product_name")
            if not product_name:
                return {"fulfillmentText": "Please provide a product name to get its uses."}
            product_response = await info_product_uses(product_name=product_name)
            uses = product_response.get("uses", "No information available.")
            return {"fulfillmentText": f"The uses of {product_name} are: {uses}"}

        # ----------------------------
        # Intent: ProductSideEffects
        # ----------------------------
        elif intent == "ProductSideEffects":
            product_name = parameters.get("product_name")
            if not product_name:
                return {"fulfillmentText": "Please provide a product name to get its side effects information."}
            product_response = await info_product_side_effects(product_name=product_name)
            side_effects = product_response.get("side_effects", "No side effects information found.")
            return {"fulfillmentText": f"The side effects of {product_name} are: {side_effects}"}

        # ----------------------------
        # Intent: FAQ
        # ----------------------------
        elif intent == "FAQ":
            faq_topic = parameters.get("faq_topic")
            if faq_topic and isinstance(faq_topic, list):
                faq_topic = faq_topic[0]
            try:
                if faq_topic:
                    faq_response = await get_faqs(topic=faq_topic)
                    faq = faq_response.get("faq")
                    if faq:
                        question_text = normalize_field(faq.get("question", ""))
                        answer_text = normalize_field(faq.get("answer", ""))
                        response_text = f"FAQ: {question_text} - {answer_text}"
                    else:
                        response_text = "Sorry, I couldn't find an FAQ for that topic."
                else:
                    faq_response = await get_faqs()
                    faqs = faq_response.get("faqs")
                    if faqs:
                        formatted_faqs = [
                            f"{normalize_field(f.get('question', ''))} - {normalize_field(f.get('answer', ''))}"
                            for f in faqs
                        ]
                        response_text = "Here are some frequently asked questions:\n" + "\n".join(formatted_faqs)
                    else:
                        response_text = "No FAQs available at the moment."
                return {"fulfillmentText": response_text}
            except Exception as e:
                return {"fulfillmentText": f"An error occurred retrieving FAQ: {str(e)}"}

        else:
            return {"fulfillmentText": "Sorry, I did not understand your request."}

    except Exception as e:
        # General error handling: consider logging errors for debugging.
        return {"fulfillmentText": f"An error occurred: {str(e)}"}
