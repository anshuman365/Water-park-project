import random
import string
from functools import wraps
from flask import session, flash, redirect, url_for
import random
import string
import qrcode
import io
import base64
import json

def generate_csrf_token(identifier):
    """Generate a simple CSRF token"""
    return f"csrf_{identifier}_{random.randint(1000, 9999)}"

def generate_booking_reference():
    """Generate a unique booking reference"""
    letters = string.ascii_uppercase
    numbers = string.digits
    return f"SW{''.join(random.choice(letters) for _ in range(3))}{''.join(random.choice(numbers) for _ in range(4))}"

def admin_required(f):
    """Decorator to require admin privileges"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        
        # In a real application, you would check if the user is an admin
        # For now, we'll just check if email is in admin list
        user_email = session.get('user_email')
        if user_email not in ['admin@splashwave.com','anshumansingh3697@gmail.com']:  # This should come from config
            flash('You do not have permission to access this page.', 'danger')
            return redirect(url_for('main.index'))
        
        return f(*args, **kwargs)
    return decorated_function

def format_currency(amount):
    """Format amount as currency"""
    return f"₹{amount:,.2f}"

def format_date(date_obj):
    """Format date object as string"""
    if not date_obj:
        return ""
    return date_obj.strftime("%d %b %Y")

# Update helpers.py

def generate_qr_code(data):
    """Generate a QR code from data and return as base64 string"""
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(json.dumps(data))
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to bytes
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    return buffered.getvalue()