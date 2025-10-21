# app/utils/payment_gateway.py
import razorpay
import logging
from flask import current_app

logger = logging.getLogger(__name__)

# app/utils/payment_gateway.py
def create_razorpay_order(amount, currency='INR', receipt=None):
    """Create a payment order with Razorpay"""
    try:
        # Validate amount - convert to float first to handle string inputs
        try:
            amount = float(amount)
        except (ValueError, TypeError):
            logger.error("Invalid amount format")
            return None

        print("Amount is:", amount)
        if amount <= 0 or amount > 10000000:  # Set a reasonable maximum limit (₹100,000)
            logger.error(f"Invalid amount: {amount}")
            return None

        client = razorpay.Client(auth=( 
            current_app.config['RAZORPAY_KEY_ID'], 
            current_app.config['RAZORPAY_KEY_SECRET'] 
        ))

        # Convert amount to paise (smallest currency unit for INR)
        amount_in_paise = int(amount * 100)
        if amount_in_paise < 100:  # Minimum amount is 100 paise (₹1)
            logger.error("Amount below minimum limit")
            return None

        order_data = {
            'amount': amount_in_paise,
            'currency': currency,
            'payment_capture': 1  # Auto capture payment
        }

        if receipt:
            order_data['receipt'] = receipt

        order = client.order.create(data=order_data)
        logger.info(f"Razorpay order created: {order['id']}")
        return order
    except Exception as e:
        logger.error(f"Razorpay order creation failed: {str(e)}")
        return None

def verify_razorpay_payment(order_id, payment_id, signature):
    """Verify payment signature from Razorpay"""
    try:
        client = razorpay.Client(auth=(
            current_app.config['RAZORPAY_KEY_ID'], 
            current_app.config['RAZORPAY_KEY_SECRET']
        ))
        
        # Verify payment signature
        params_dict = {
            'razorpay_order_id': order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature
        }
        
        result = client.utility.verify_payment_signature(params_dict)
        logger.info(f"Payment verification result: {result}")
        return result
    except Exception as e:
        logger.error(f"Payment verification failed: {str(e)}")
        return False