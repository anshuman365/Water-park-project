# booking.py - Fixed version with better error handling
from flask import Blueprint, render_template, request, flash, redirect, url_for, session, jsonify, current_app
from app import db
from app.models import Booking, User
from app.utils.helpers import generate_booking_reference
from app.utils.payment_gateway import create_razorpay_order, verify_razorpay_payment
from datetime import datetime
import qrcode
import io
import base64
import json
import logging

logger = logging.getLogger(__name__)

booking_bp = Blueprint('booking', __name__)

# Define ticket types with their properties
TICKET_TYPES = {
    'adult': {'price': 1200, 'label': 'One-Day Pass'},
    'child': {'price': 800, 'label': 'Child Pass'},
    'senior': {'price': 600, 'label': 'Senior Citizen'},
    'family': {'price': 3000, 'label': 'Family Package'}
}

@booking_bp.route('/tickets')
def tickets():
    return render_template('tickets.html', now=datetime.now(), ticket_types=TICKET_TYPES)

@booking_bp.route('/payment')
def payment():
    # Check if user has pending booking
    if 'pending_booking' not in session:
        flash('No pending booking found. Please start over.', 'danger')
        return redirect(url_for('booking.tickets'))
    
    # Get booking details from session
    booking_details = session['pending_booking']
    
    # Create Razorpay order
    order_receipt = f"booking_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    order = create_razorpay_order(booking_details['total_amount'], receipt=order_receipt)
    
    if not order:
        flash('Failed to initialize payment. Please try again.', 'danger')
        return redirect(url_for('booking.tickets'))
    
    # Update session with order details
    session['pending_booking']['razorpay_order_id'] = order['id']
    session.modified = True
    
    return render_template('payment.html', 
                         booking_details=session['pending_booking'],
                         razorpay_order_id=order['id'],
                         razorpay_key=current_app.config['RAZORPAY_KEY_ID'])

@booking_bp.route('/initiate-payment', methods=['POST'])
def initiate_payment():
    try:
        print("Initiate payment endpoint hit")  # Debugging
        print(f"Form data: {request.form}")  # Debugging
        
        # Get form data
        ticket_type_key = request.form.get('ticket_type')
        quantity = int(request.form.get('quantity', 1))
        visit_date_str = request.form.get('visit_date')
        
        # Validate inputs
        if not all([ticket_type_key, visit_date_str]):
            return jsonify({'success': False, 'message': 'Missing required fields.'})
        
        # Validate ticket type
        if ticket_type_key not in TICKET_TYPES:
            return jsonify({'success': False, 'message': 'Invalid ticket type selected.'})
        
        try:
            visit_date = datetime.strptime(visit_date_str, '%Y-%m-%d').date()
            if visit_date < datetime.now().date():
                return jsonify({'success': False, 'message': 'Visit date cannot be in the past.'})
        except ValueError:
            return jsonify({'success': False, 'message': 'Invalid date format.'})
        
        # Calculate price based on ticket type
        total_amount = TICKET_TYPES[ticket_type_key]['price'] * quantity
        
        # Store booking details in session
        session['pending_booking'] = {
            'ticket_type': ticket_type_key,
            'ticket_label': TICKET_TYPES[ticket_type_key]['label'],
            'quantity': quantity,
            'visit_date': visit_date_str,
            'total_amount': total_amount
        }
        print("added session",session['pending_booking'] )
        return jsonify({
            'success': True,
            'redirect': url_for('booking.payment')
        })
        
    except Exception as e:
        logger.error(f"Error initiating payment: {str(e)}")
        return jsonify({'success': False, 'message': 'An error occurred. Please try again.'})

@booking_bp.route('/verify-payment', methods=['POST'])
def verify_payment():
    try:
        # Get payment details
        razorpay_order_id = request.form.get('razorpay_order_id')
        razorpay_payment_id = request.form.get('razorpay_payment_id')
        razorpay_signature = request.form.get('razorpay_signature')
        
        if not all([razorpay_order_id, razorpay_payment_id, razorpay_signature]):
            return jsonify({'success': False, 'message': 'Missing payment details.'})
        
        # Verify payment signature
        is_valid = verify_razorpay_payment(razorpay_order_id, razorpay_payment_id, razorpay_signature)
        
        if not is_valid:
            return jsonify({'success': False, 'message': 'Payment verification failed.'})
        
        # Get pending booking from session
        pending_booking = session.get('pending_booking')
        if not pending_booking:
            return jsonify({'success': False, 'message': 'Invalid booking session. Please start over.'})
        
        # Check if user is logged in
        user_id = session.get('user_id')
        if not user_id:
            # Keep the booking in session for after login
            session['pending_booking']['payment_id'] = razorpay_payment_id
            session['pending_booking']['payment_verified'] = True
            session.modified = True
            return jsonify({'success': True, 'redirect': url_for('auth.login')})
        
        # Create booking for logged in user
        booking_reference = generate_booking_reference()
        
        new_booking = Booking(
            user_id=user_id,
            ticket_type=pending_booking['ticket_type'],
            quantity=pending_booking['quantity'],
            visit_date=datetime.strptime(pending_booking['visit_date'], '%Y-%m-%d').date(),
            total_amount=pending_booking['total_amount'],
            booking_reference=booking_reference,
            payment_id=razorpay_payment_id,
            status='confirmed'
        )
        
        try:
            db.session.add(new_booking)
            db.session.commit()
            
            # Clear pending booking from session
            session.pop('pending_booking', None)
            
            return jsonify({
                'success': True, 
                'redirect': url_for('booking.booking_confirmation', reference=booking_reference)
            })
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Booking creation failed: {str(e)}")
            return jsonify({'success': False, 'message': 'Failed to create booking. Please contact support.'})
    
    except Exception as e:
        logger.error(f"Error verifying payment: {str(e)}")
        return jsonify({'success': False, 'message': 'An error occurred during payment verification.'})

@booking_bp.route('/confirmation/<reference>')
def booking_confirmation(reference):
    booking = Booking.query.filter_by(booking_reference=reference).first_or_404()
    # Add the ticket label for display
    booking.ticket_label = TICKET_TYPES.get(booking.ticket_type, {}).get('label', 'Unknown Ticket Type')
    
    # Generate QR code with more secure data
    qr_data = {
        'booking_reference': booking.booking_reference,
        'ticket_type': booking.ticket_type,
        'quantity': booking.quantity,
        'visit_date': booking.visit_date.strftime('%Y-%m-%d'),
        'user_id': booking.user_id,
        'payment_id': booking.payment_id
    }
    
    # Add a simple hash for verification
    import hashlib
    verification_str = f"{booking.booking_reference}{booking.user_id}{booking.payment_id}"
    qr_data['verification_hash'] = hashlib.md5(verification_str.encode()).hexdigest()
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(json.dumps(qr_data))
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64 for embedding in HTML
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    qr_code_b64 = base64.b64encode(buffered.getvalue()).decode()
    
    return render_template('booking_confirmation.html', booking=booking, qr_code_b64=qr_code_b64)

# Handle pending bookings after login
@booking_bp.route('/complete-pending-booking')
def complete_pending_booking():
    if 'pending_booking' not in session or not session['pending_booking'].get('payment_verified'):
        flash('No verified pending booking found.', 'danger')
        return redirect(url_for('main.index'))
    
    pending_booking = session['pending_booking']
    user_id = session.get('user_id')
    
    if not user_id:
        flash('Please login to complete your booking.', 'info')
        return redirect(url_for('auth.login'))
    
    # Create booking
    booking_reference = generate_booking_reference()
    
    new_booking = Booking(
        user_id=user_id,
        ticket_type=pending_booking['ticket_type'],
        quantity=pending_booking['quantity'],
        visit_date=datetime.strptime(pending_booking['visit_date'], '%Y-%m-%d').date(),
        total_amount=pending_booking['total_amount'],
        booking_reference=booking_reference,
        payment_id=pending_booking.get('payment_id'),
        status='confirmed'
    )
    
    try:
        db.session.add(new_booking)
        db.session.commit()
        
        # Clear pending booking from session
        session.pop('pending_booking', None)
        
        flash(f'Booking confirmed! Your reference number is: {booking_reference}', 'success')
        return redirect(url_for('booking.booking_confirmation', reference=booking_reference))
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Pending booking completion failed: {str(e)}")
        flash('There was an error completing your booking. Please contact support.', 'danger')
        return redirect(url_for('booking.tickets'))