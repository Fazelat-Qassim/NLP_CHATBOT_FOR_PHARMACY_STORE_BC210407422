from fastapi import APIRouter, Request
import jwt, re
from src.app.config import SECRET_KEY, ALGORITHM

# Business logic functions
from src.app.orders import (
    place_order as orders_place_order,
    track_order as orders_track_order,
    cancel_order as orders_cancel_order,
    PlaceOrderModel,
    OrderItemModel
)
from src.app.product_info import (
    product_uses as info_product_uses,
    product_side_effects as info_product_side_effects
)
from src.app.availability import check_availability as avail_check_availability
from src.app.faqs import get_faqs

router = APIRouter()


def normalize_dosage(raw: str) -> str:
    return re.sub(r"(\d+)\s*mg", r"\1 mg", raw, flags=re.IGNORECASE).strip()

def normalize_field(v):
    if isinstance(v, list):
        return " ".join(str(x) for x in v)
    return str(v)

# Helper to extract context by suffix
def get_context(contexts, suffix: str):
    return next((c for c in contexts if c['name'].endswith(f"/contexts/{suffix}")), None)

@router.post("/webhook", tags=["Dialogflow"])
async def dialogflow_webhook(request: Request):
    req = await request.json()
    session = req.get('session')
    intent = req.get('queryResult', {}).get('intent', {}).get('displayName', '')
    params = req.get('queryResult', {}).get('parameters', {})
    contexts = req.get('queryResult', {}).get('outputContexts', [])

    # Auth handling
    auth_ctx = get_context(contexts, 'auth')
    token = auth_ctx['parameters'].get('token') if auth_ctx else None
    current_user = None
    if token:
        try:
            pl = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            current_user = { 'id': pl.get('id'), 'username': pl.get('sub'), 'email': pl.get('email') }
        except jwt.PyJWTError:
            return { 'fulfillmentText': 'Invalid or expired token. Please log in again.' }

    # Cart context for building order gradually
    cart_ctx = get_context(contexts, 'cart')
    cart = cart_ctx['parameters'].get('items', []) if cart_ctx else []

    # LOGIN: store token
    if intent == 'LoginIntent':
        tok = params.get('token')
        if not tok:
            return { 'fulfillmentText': 'Login failed: token missing.' }
        try:
            jwt.decode(tok, SECRET_KEY, algorithms=[ALGORITHM])
        except jwt.PyJWTError:
            return { 'fulfillmentText': 'Invalid token.' }
        return {
            'fulfillmentText': 'Login successful!',
            'outputContexts': [{
                'name': f"{session}/contexts/auth",
                'lifespanCount': 50,
                'parameters': {'token': tok}
            }]
        }

    # Protected intents
    protected = {'CheckoutIntent', 'TrackOrder', 'CancelOrder'}
    if intent in protected and not current_user:
        return { 'fulfillmentText': 'Authentication required. Please login first.' }

    # ADD or REMOVE items in cart
    if intent == 'PlaceOrder':
        action = params.get('action', 'add')
        name = params.get('medicine_name')
        dose = normalize_dosage(params.get('dosage',''))
        qty = int(params.get('quantity',1))
        if not name or not dose:
            return { 'fulfillmentText': 'Please tell me which medicine and dosage to add or remove.' }

        if action == 'add':
            cart.append({ 'medicine_name': name.strip(), 'dosage': dose, 'quantity': qty })
            msg = f"Added {qty} of {name} {dose} to your cart."
        elif action == 'remove':
            cart = [i for i in cart if not (i['medicine_name']==name.strip() and i['dosage']==dose)]
            msg = f"Removed {name} {dose} from your cart."
        else:
            msg = 'Unknown action. Use add or remove.'

        return {
            'fulfillmentText': msg,
            'outputContexts': [{
                'name': f"{session}/contexts/cart",
                'lifespanCount': 50,
                'parameters': {'items': cart}
            }]
        }

    # LIST cart
    if intent == 'CartSummary':
        if not cart:
            return { 'fulfillmentText': 'Your cart is empty.' }
        lines = [f"{i['quantity']} x {i['medicine_name']} {i['dosage']}" for i in cart]
        return { 'fulfillmentText': 'Your cart: ' + '; '.join(lines) }

    # CHECKOUT: finalize order with receiver details
    if intent == 'CheckoutIntent':
        if not current_user:
            return { 'fulfillmentText': 'Please login to checkout.' }
        if not cart:
            return { 'fulfillmentText': 'Your cart is empty.' }

        # Receiver details from parameters
        receiver_name = params.get('receiver_name', 'Customer')
        use_default_delivery = params.get('use_default_delivery', True)
        delivery_address = params.get('delivery_address')
        phone_number = params.get('phone_number')
        # Ensure custom details provided if not using default
        if not use_default_delivery and (not delivery_address or not phone_number):
            return { 'fulfillmentText': 'Please provide delivery address and phone number.' }

        # Build order items
        items = [OrderItemModel(
            medicine_name=i['medicine_name'],
            dosage=i['dosage'],
            quantity=i['quantity']
        ) for i in cart]

        # Create order payload
        payload = PlaceOrderModel(
            receiver_name=receiver_name,
            use_default_delivery=use_default_delivery,
            delivery_address=delivery_address if not use_default_delivery else None,
            phone_number=phone_number if not use_default_delivery else None,
            items=items
        )
        resp = await orders_place_order(payload, current_user=current_user)
        return {
            'fulfillmentText': (
                f"Order placed! ID: {resp.get('order_id')}, total: {resp.get('total_payment')} rupees."
            )
        }

    # Track
    if intent == 'TrackOrder':
        oid = params.get('order_id')
        if not oid:
            return {'fulfillmentText':'Please provide order id.'}
        info = await orders_track_order(int(oid), current_user=current_user)
        return { 'fulfillmentText': f"Status: {info.get('status','unknown')}" }

    # Cancel
    if intent == 'CancelOrder':
        oid = params.get('order_id')
        if not oid:
            return {'fulfillmentText':'Please provide order id to cancel.'}
        res = await orders_cancel_order(int(oid), current_user=current_user)
        return { 'fulfillmentText': res.get('message','Order cancelled.') }

    # Public intents
    if intent == 'CheckAvailability':
        brand = params.get('brand_name')
        dose_raw = params.get('dosage')
        if not brand or not dose_raw:
            return {'fulfillmentText':'Provide brand and dosage.'}
        dose = normalize_dosage(dose_raw)
        av = await avail_check_availability(brand_name=brand, dosage=dose)
        if av.get('availability','').lower() == 'in stock':
            return {
                'fulfillmentText': (
                    f"{brand} {dose} in stock at {av.get('price')} rupees "
                    f"({av.get('stock')} units)."
                )
            }
        return { 'fulfillmentText': av.get('message', f"{brand} {dose} not available.") }

    if intent == 'ProductUses':
        pn = params.get('product_name')
        if not pn:
            return {'fulfillmentText':'Provide product name.'}
        uses = (await info_product_uses(product_name=pn)).get('uses','No info.')
        return { 'fulfillmentText': f"Uses of {pn}: {uses}" }

    if intent == 'ProductSideEffects':
        pn = params.get('product_name')
        if not pn:
            return {'fulfillmentText':'Provide product name.'}
        se = (await info_product_side_effects(product_name=pn)).get('side_effects','No info.')
        return { 'fulfillmentText': f"Side effects of {pn}: {se}" }

    if intent == 'FAQ':
        topic = params.get('faq_topic')
        if topic and isinstance(topic,list):
            topic = topic[0]
        try:
            if topic:
                faq = (await get_faqs(topic=topic)).get('faq')
                if faq and faq.get('question') and faq.get('answer'):
                    return {
                        'fulfillmentText': (
                            f"FAQ: {normalize_field(faq['question'])} - "
                            f"{normalize_field(faq['answer'])}"
                        )
                    }
                return {'fulfillmentText':'No FAQ found.'}
            faqs = (await get_faqs()).get('faqs', [])
            if not faqs:
                return {'fulfillmentText':'No FAQs available.'}
            lines = [
                f"{normalize_field(f['question'])} - {normalize_field(f['answer'])}" for f in faqs
            ]
            return { 'fulfillmentText': 'FAQs: ' + '; '.join(lines) }
        except Exception as e:
            return { 'fulfillmentText': f"Error retrieving FAQ: {e}" }

    return { 'fulfillmentText': 'Sorry, I did not understand your request.' }
