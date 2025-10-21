# Create a new file: app/routes/food.py
from flask import Blueprint, render_template, request, flash, redirect, url_for, session, jsonify, current_app
from app import db
from app.models import Restaurant, MenuItem, TableReservation, FoodOrder, OrderItem, FoodPackageOrder, User, RestaurantTable
from app.utils.helpers import admin_required, generate_booking_reference, generate_qr_code
from app.utils.payment_gateway import create_razorpay_order, verify_razorpay_payment
from datetime import datetime, time
import os
import json
from werkzeug.utils import secure_filename
import random
import string

food_bp = Blueprint('food', __name__)

FOOD_PACKAGES = {
    'basic': {
        'name': 'Basic Meal Package',
        'price': 499,
        'description': 'One main course + one drink',
        'details': 'Choice of 5 main courses, Soft drink or juice, Available at all restaurants',
        'discount': 0  # No additional discount
    },
    'family': {
        'name': 'Family Meal Package',
        'price': 1499,
        'description': 'Four main courses + four drinks + one dessert',
        'details': 'Choice of 8 main courses, Four drinks of choice, One dessert to share',
        'discount': 10  # 10% discount on additional orders
    },
    'refill': {
        'name': 'Unlimited Refills Package',
        'price': 299,
        'description': 'Unlimited soft drinks throughout your visit',
        'details': 'Unlimited fountain drinks, Refill at any location, Souvenir cup included, Ice refills available',
        'discount': 15  # 15% discount on food items
    }
}

def generate_payment_code():
    """Generate a random 6-digit payment code"""
    return ''.join(random.choices(string.digits, k=6))

def generate_time_slots(opening_time, closing_time, interval_minutes=30):
    """Generate time slots between opening and closing times"""
    if not opening_time or not closing_time:
        return []
    
    slots = []
    current_time = datetime.combine(datetime.today(), opening_time)
    end_time = datetime.combine(datetime.today(), closing_time)
    
    while current_time <= end_time:
        slots.append(current_time.time())
        current_time += timedelta(minutes=interval_minutes)
    
    return slots

@food_bp.route('/restaurants')
def get_restaurants():
    restaurants = Restaurant.query.filter_by(is_active=True).all()
    restaurants_data = []
    
    for restaurant in restaurants:
        restaurants_data.append({
            'id': restaurant.id,
            'name': restaurant.name,
            'description': restaurant.description,
            'cuisine_type': restaurant.cuisine_type,
            'price_range': restaurant.price_range,
            'opening_time': restaurant.opening_time.strftime('%H:%M') if restaurant.opening_time else '',
            'closing_time': restaurant.closing_time.strftime('%H:%M') if restaurant.closing_time else '',
            'location': restaurant.location,
            'image_url': restaurant.image_url,
            'accepts_reservations': restaurant.accepts_reservations
        })
    
    return jsonify(restaurants_data)

@food_bp.route('/restaurant/<int:restaurant_id>/reserve', methods=['GET', 'POST'])
def reserve_table(restaurant_id):
    if 'user_id' not in session:
        flash('Please log in to make a reservation', 'warning')
        return redirect(url_for('auth.login'))
    
    restaurant = Restaurant.query.get_or_404(restaurant_id)
    
    if request.method == 'POST':
        reservation_date = request.form['reservation_date']
        reservation_time = request.form['reservation_time']
        party_size = int(request.form['party_size'])
        special_requests = request.form.get('special_requests', '')
        table_type = request.form.get('table_type', 'normal')
        
        # Convert date and time strings to appropriate formats
        try:
            reservation_date_obj = datetime.strptime(reservation_date, '%Y-%m-%d').date()
            reservation_time_obj = datetime.strptime(reservation_time, '%H:%M').time()
        except ValueError:
            flash('Invalid date or time format', 'danger')
            return render_template('food/reservation.html', restaurant=restaurant)
        
        # Check if the restaurant is open at this time
        if (restaurant.opening_time and reservation_time_obj < restaurant.opening_time) or \
           (restaurant.closing_time and reservation_time_obj > restaurant.closing_time):
            flash('Restaurant is not open at the selected time', 'danger')
            return render_template('food/reservation.html', restaurant=restaurant)
        
        # Find an available table
        available_table = RestaurantTable.query.filter(
            RestaurantTable.restaurant_id == restaurant_id,
            RestaurantTable.table_type == table_type,
            RestaurantTable.max_capacity >= party_size,
            RestaurantTable.is_available == True,
            ~exists().where(
                and_(
                    TableReservation.restaurant_id == restaurant_id,
                    TableReservation.reservation_date == reservation_date_obj,
                    TableReservation.reservation_time == reservation_time_obj,
                    TableReservation.table_id == RestaurantTable.id,
                    TableReservation.status != 'cancelled'
                )
            )
        ).first()
        
        if not available_table:
            flash('No available tables for the selected criteria', 'danger')
            return render_template('food/reservation.html', restaurant=restaurant)
        
        # Calculate reservation fee (VIP tables cost extra)
        reservation_fee = 100 if table_type == 'vip' else 0
        
        # Create reservation
        reservation = TableReservation(
            user_id=session['user_id'],
            restaurant_id=restaurant_id,
            table_id=available_table.id,
            reservation_date=reservation_date_obj,
            reservation_time=reservation_time_obj,
            party_size=party_size,
            special_requests=special_requests,
            reservation_fee=reservation_fee
        )
        
        try:
            db.session.add(reservation)
            db.session.commit()
            
            # Send confirmation email (optional)
            # send_reservation_confirmation(reservation)
            
            flash(f'Table {available_table.table_number} reserved successfully!', 'success')
            return redirect(url_for('food.menu', restaurant_id=restaurant_id))
        except Exception as e:
            db.session.rollback()
            flash('Error creating reservation. Please try again.', 'danger')
    
    # Get available time slots for the restaurant
    available_time_slots = generate_time_slots(restaurant.opening_time, restaurant.closing_time)
    
    return render_template('food/reservation.html', 
                         restaurant=restaurant, 
                         available_time_slots=available_time_slots)

@food_bp.route('/menu/<int:restaurant_id>')
def menu(restaurant_id):
    restaurant = Restaurant.query.get_or_404(restaurant_id)
    menu_items = MenuItem.query.filter_by(restaurant_id=restaurant_id, is_available=True).all()
    
    # Group menu items by category
    menu_by_category = {}
    for item in menu_items:
        if item.category not in menu_by_category:
            menu_by_category[item.category] = []
        menu_by_category[item.category].append(item)
    
    return render_template('food/menu.html', restaurant=restaurant, menu_by_category=menu_by_category)

@food_bp.route('/checkout/<int:restaurant_id>')
def checkout(restaurant_id):
    if 'user_id' not in session:
        flash('Please log in to place an order', 'warning')
        return redirect(url_for('auth.login'))
    
    restaurant = Restaurant.query.get_or_404(restaurant_id)
    return render_template('food/checkout.html', restaurant=restaurant)

# Update the place_order function in food.py

@food_bp.route('/order/<int:restaurant_id>', methods=['POST'])
def place_order(restaurant_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Please log in to place an order'})
    
    data = request.get_json()
    cart_items = data.get('cart', [])
    order_type = data.get('order_type', 'dine_in')
    special_instructions = data.get('special_instructions', '')
    payment_method = data.get('payment_method', 'razorpay')
    
    if not cart_items:
        return jsonify({'success': False, 'message': 'Your cart is empty'})
    
    # Check if user has a reservation today at this restaurant
    today = datetime.now().date()
    reservation = TableReservation.query.filter(
        TableReservation.user_id == session['user_id'],
        TableReservation.restaurant_id == restaurant_id,
        TableReservation.reservation_date == today,
        TableReservation.status == 'confirmed'
    ).first()
    
    # Calculate total amount with possible discount
    total_amount = 0
    order_items = []
    reservation_discount = 0
    
    for item in cart_items:
        menu_item = MenuItem.query.get(item['id'])
        if not menu_item or not menu_item.is_available:
            return jsonify({'success': False, 'message': f'Item {item.get("name", "")} is not available'})
        
        # Validate quantity
        try:
            quantity = int(item['quantity'])
            if quantity <= 0:
                return jsonify({'success': False, 'message': f'Invalid quantity for {item.get("name", "")}'})
        except (ValueError, TypeError):
            return jsonify({'success': False, 'message': f'Invalid quantity for {item.get("name", "")}'})
        
        # Apply 18% discount if user has a reservation today
        item_price = menu_item.price
        if reservation and not item.get('is_package', False):
            item_price = item_price * 0.82  # 18% discount
            reservation_discount += (menu_item.price * 0.18) * quantity
        
        item_total = item_price * quantity
        total_amount += item_total
        
        order_items.append({
            'menu_item': menu_item,
            'quantity': quantity,
            'price': item_price,  # Discounted price if applicable
            'original_price': menu_item.price,  # Original price for reference
            'special_requests': item.get('special_requests', '')
        })
    
    # Add reservation fee if applicable
    if reservation and order_type == 'dine_in':
        total_amount += reservation.reservation_fee
    
    # Validate total amount
    if total_amount <= 0:
        return jsonify({'success': False, 'message': 'Invalid order total'})
    
    # Create order
    order = FoodOrder(
        user_id=session['user_id'],
        restaurant_id=restaurant_id,
        order_type=order_type,
        total_amount=total_amount,
        special_instructions=special_instructions,
        reservation_id=reservation.id if reservation else None
    )
    
    db.session.add(order)
    db.session.flush()  # Get the order ID
    
    # Add order items
    for item_data in order_items:
        order_item = OrderItem(
            order_id=order.id,
            menu_item_id=item_data['menu_item'].id,
            quantity=item_data['quantity'],
            price=item_data['price'],
            special_requests=item_data['special_requests']
        )
        db.session.add(order_item)
    
    # Handle payment based on method
    if payment_method == 'razorpay':
        # Create Razorpay order
        razorpay_order = create_razorpay_order(total_amount, receipt=f"food_order_{order.id}")
        
        if not razorpay_order:
            db.session.rollback()
            return jsonify({'success': False, 'message': 'Payment gateway error'})
        
        order.payment_id = razorpay_order['id']
        db.session.commit()
        
        return jsonify({
            'success': True,
            'order_id': order.id,
            'razorpay_order_id': razorpay_order['id'],
            'amount': total_amount * 100,  # Convert to paise
            'currency': 'INR',
            'key': current_app.config['RAZORPAY_KEY_ID'],
            'payment_method': 'razorpay',
            'reservation_discount': reservation_discount,
            'has_reservation': reservation is not None
        })
    else:
        # For pay at counter, generate a payment code
        payment_code = generate_payment_code()
        
        # Update order with payment code
        order.payment_code = payment_code
        order.payment_status = 'pending'
        db.session.commit()
        
        # Generate QR code for payment
        qr_data = {
            'order_id': order.id,
            'payment_code': payment_code,
            'restaurant_id': order.restaurant_id,
            'total_amount': order.total_amount
        }
        
        qr_image = generate_qr_code(qr_data)
        qr_filename = f"payment_{order.id}_qr.png"
        qr_path = os.path.join(current_app.root_path, 'static', 'qrcodes', qr_filename)
        
        os.makedirs(os.path.dirname(qr_path), exist_ok=True)
        
        with open(qr_path, 'wb') as f:
            f.write(qr_image)
        
        order.qr_code = qr_filename
        db.session.commit()
        
        return jsonify({
            'success': True,
            'order_id': order.id,
            'payment_method': 'pay_at_counter',
            'payment_code': payment_code,
            'qr_code': url_for('static', filename=f'qrcodes/{qr_filename}'),
            'reservation_discount': reservation_discount,
            'has_reservation': reservation is not None
        })

@food_bp.route('/verify-payment-code', methods=['POST'])
@admin_required
def verify_payment_code():
    data = request.get_json()
    payment_code = data.get('payment_code')
    
    if not payment_code:
        return jsonify({'success': False, 'message': 'Payment code is required'})
    
    # Check for food orders first
    order = FoodOrder.query.filter_by(payment_code=payment_code).first()
    order_type = 'food'
    
    if not order:
        # Check for package orders
        order = FoodPackageOrder.query.filter_by(payment_code=payment_code).first()
        order_type = 'package'
        if not order:
            return jsonify({'success': False, 'message': 'Invalid payment code'})
    
    if order_type == 'food':
        # Format order items for response
        items = []
        for item in order.items:
            items.append({
                'name': item.menu_item.name,
                'quantity': item.quantity,
                'price': item.price,
                'special_requests': item.special_requests
            })
        
        return jsonify({
            'success': True,
            'order_type': 'food',
            'order': {
                'id': order.id,
                'user': {'name': order.user.name},
                'restaurant': {'name': order.restaurant.name},
                'order_type': order.order_type,
                'total_amount': order.total_amount,
                'status': order.status,
                'payment_status': order.payment_status,
                'special_instructions': order.special_instructions,
                'items': items
            }
        })
    else:
        # Package order
        return jsonify({
            'success': True,
            'order_type': 'package',
            'order': {
                'id': order.id,
                'user': {'name': order.user.name},
                'package_type': order.package_type,
                'quantity': order.quantity,
                'visit_date': order.visit_date.strftime('%Y-%m-%d'),
                'total_amount': order.total_amount,
                'status': order.status,
                'payment_status': order.payment_status
            }
        })

@food_bp.route('/confirm-counter-payment', methods=['POST'])
@admin_required
def confirm_counter_payment():
    data = request.get_json()
    order_id = data.get('order_id')
    
    if not order_id:
        return jsonify({'success': False, 'message': 'Order ID is required'})
    
    order = FoodOrder.query.get(order_id)
    
    if not order:
        return jsonify({'success': False, 'message': 'Order not found'})
    
    order.payment_status = 'completed'
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Payment confirmed successfully'})

@food_bp.route('/order/confirm', methods=['POST'])
def confirm_order():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Please log in'})
    
    data = request.get_json()
    order_id = data.get('order_id')
    payment_id = data.get('payment_id')
    signature = data.get('signature')
    
    order = FoodOrder.query.get(order_id)
    if not order or order.user_id != session['user_id']:
        return jsonify({'success': False, 'message': 'Invalid order'})
    
    # Verify payment
    if verify_razorpay_payment(order.payment_id, payment_id, signature):
        order.payment_status = 'completed'
        order.status = 'confirmed'
        
        # Generate QR code
        qr_data = {
            'order_id': order.id,
            'restaurant_id': order.restaurant_id,
            'user_id': order.user_id,
            'total_amount': order.total_amount,
            'items': [{
                'name': item.menu_item.name,
                'quantity': item.quantity,
                'price': item.price
            } for item in order.items]
        }
        
        qr_image = generate_qr_code(qr_data)
        qr_filename = f"food_order_{order.id}_qr.png"
        qr_path = os.path.join(current_app.root_path, 'static', 'qrcodes', qr_filename)
        
        os.makedirs(os.path.dirname(qr_path), exist_ok=True)
        
        with open(qr_path, 'wb') as f:
            f.write(qr_image)
        
        order.qr_code = qr_filename
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Order confirmed successfully',
            'qr_code': url_for('static', filename=f'qrcodes/{qr_filename}')
        })
    else:
        order.payment_status = 'failed'
        order.status = 'cancelled'
        db.session.commit()
        return jsonify({'success': False, 'message': 'Payment verification failed'})

@food_bp.route('/reservation', methods=['POST'])
def make_reservation():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Please log in to make a reservation'})
    
    data = request.get_json()
    restaurant_id = data.get('restaurant_id')
    reservation_date = data.get('reservation_date')
    reservation_time = data.get('reservation_time')
    party_size = data.get('party_size')
    special_requests = data.get('special_requests', '')
    
    # Validate data
    try:
        reservation_date = datetime.strptime(reservation_date, '%Y-%m-%d').date()
        reservation_time = datetime.strptime(reservation_time, '%H:%M').time()
    except ValueError:
        return jsonify({'success': False, 'message': 'Invalid date or time format'})
    
    # Check if restaurant accepts reservations
    restaurant = Restaurant.query.get(restaurant_id)
    if not restaurant or not restaurant.accepts_reservations:
        return jsonify({'success': False, 'message': 'This restaurant does not accept reservations'})
    
    # Check if the time is within opening hours
    if reservation_time < restaurant.opening_time or reservation_time > restaurant.closing_time:
        return jsonify({'success': False, 'message': 'Reservation time is outside of operating hours'})
    
    # Check for existing reservations at the same time
    existing_reservation = TableReservation.query.filter_by(
        restaurant_id=restaurant_id,
        reservation_date=reservation_date,
        reservation_time=reservation_time
    ).first()
    
    if existing_reservation:
        return jsonify({'success': False, 'message': 'This time slot is already booked'})
    
    # Create reservation
    reservation = TableReservation(
        user_id=session['user_id'],
        restaurant_id=restaurant_id,
        reservation_date=reservation_date,
        reservation_time=reservation_time,
        party_size=party_size,
        special_requests=special_requests
    )
    
    db.session.add(reservation)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Reservation made successfully',
        'reservation_id': reservation.id
    })
    
@food_bp.route('/packages')
def food_packages():
    return render_template('food/packages.html', packages=FOOD_PACKAGES)

@food_bp.route('/package/order', methods=['POST'])
def order_food_package():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Please log in to purchase a food package'})
    
    data = request.get_json()
    package_type = data.get('package_type')
    quantity = data.get('quantity', 1)
    visit_date = data.get('visit_date')
    
    # Validate data
    try:
        visit_date = datetime.strptime(visit_date, '%Y-%m-%d').date()
        quantity = int(quantity)
        if quantity <= 0:
            return jsonify({'success': False, 'message': 'Quantity must be at least 1'})
    except (ValueError, TypeError):
        return jsonify({'success': False, 'message': 'Invalid date format or quantity'})
    
    if package_type not in FOOD_PACKAGES:
        return jsonify({'success': False, 'message': 'Invalid package type'})
    
    # Check if user has a reservation on the visit date
    reservation = TableReservation.query.filter(
        TableReservation.user_id == session['user_id'],
        TableReservation.reservation_date == visit_date,
        TableReservation.status == 'confirmed'
    ).first()
    
    # Apply package discount
    package = FOOD_PACKAGES[package_type]
    total_amount = package['price'] * quantity
    
    # Apply additional discount if user has a reservation
    if reservation:
        total_amount = total_amount * (1 - package['discount'] / 100)
    
    # Create package order
    package_order = FoodPackageOrder(
        user_id=session['user_id'],
        package_type=package_type,
        quantity=quantity,
        visit_date=visit_date,
        total_amount=total_amount,
        reservation_id=reservation.id if reservation else None
    )
    
    db.session.add(package_order)
    db.session.flush()  # Get the order ID
    
    # Create Razorpay order
    razorpay_order = create_razorpay_order(total_amount, receipt=f"food_package_{package_order.id}")
    
    if not razorpay_order:
        db.session.rollback()
        return jsonify({'success': False, 'message': 'Payment gateway error'})
    
    package_order.payment_id = razorpay_order['id']
    db.session.commit()
    
    return jsonify({
        'success': True,
        'order_id': package_order.id,
        'razorpay_order_id': razorpay_order['id'],
        'amount': total_amount * 100,  # Convert to paise
        'currency': 'INR',
        'key': current_app.config['RAZORPAY_KEY_ID'],
        'package_discount': package['discount'],
        'has_reservation': reservation is not None
    })

@food_bp.route('/package/confirm', methods=['POST'])
def confirm_package_order():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Please log in'})
    
    data = request.get_json()
    order_id = data.get('order_id')
    payment_id = data.get('payment_id')
    signature = data.get('signature')
    
    order = FoodPackageOrder.query.get(order_id)
    if not order or order.user_id != session['user_id']:
        return jsonify({'success': False, 'message': 'Invalid order'})
    
    # Verify payment
    if verify_razorpay_payment(order.payment_id, payment_id, signature):
        order.payment_status = 'completed'
        order.status = 'confirmed'
        
        # Generate QR code
        qr_data = {
            'package_order_id': order.id,
            'package_type': order.package_type,
            'quantity': order.quantity,
            'visit_date': order.visit_date.isoformat(),
            'total_amount': order.total_amount
        }
        
        qr_image = generate_qr_code(qr_data)
        qr_filename = f"food_package_{order.id}_qr.png"
        qr_path = os.path.join(current_app.root_path, 'static', 'qrcodes', qr_filename)
        
        os.makedirs(os.path.dirname(qr_path), exist_ok=True)
        
        with open(qr_path, 'wb') as f:
            f.write(qr_image)
        
        order.qr_code = qr_filename
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Package order confirmed successfully',
            'qr_code': url_for('static', filename=f'qrcodes/{qr_filename}')
        })
    else:
        order.payment_status = 'failed'
        order.status = 'cancelled'
        db.session.commit()
        return jsonify({'success': False, 'message': 'Payment verification failed'})

@food_bp.route('/orders')
def my_orders():
    if 'user_id' not in session:
        flash('Please log in to view your orders', 'warning')
        return redirect(url_for('auth.login'))
    
    food_orders = FoodOrder.query.filter_by(user_id=session['user_id']).order_by(
        FoodOrder.order_date.desc()
    ).all()
    
    package_orders = FoodPackageOrder.query.filter_by(user_id=session['user_id']).order_by(
        FoodPackageOrder.created_at.desc()
    ).all()
    
    return render_template('food/my_orders.html', food_orders=food_orders, package_orders=package_orders)

# Admin routes for managing food orders
@food_bp.route('/admin/orders')
@admin_required
def admin_orders():
    orders = FoodOrder.query.order_by(FoodOrder.order_date.desc()).all()
    return render_template('admin/food_orders.html', orders=orders)

@food_bp.route('/admin/order/<int:order_id>/update', methods=['POST'])
@admin_required
def update_order_status(order_id):
    order = FoodOrder.query.get_or_404(order_id)
    new_status = request.form.get('status')
    
    if new_status in ['pending', 'confirmed', 'preparing', 'ready', 'completed', 'cancelled']:
        order.status = new_status
        db.session.commit()
        flash('Order status updated successfully', 'success')
    else:
        flash('Invalid status', 'danger')
    
    return redirect(url_for('food.admin_orders'))

@food_bp.route('/admin/package-orders')
@admin_required
def admin_package_orders():
    orders = FoodPackageOrder.query.order_by(FoodPackageOrder.created_at.desc()).all()
    return render_template('admin/package_orders.html', orders=orders)

@food_bp.route('/admin/package-order/<int:order_id>/details')
@admin_required
def get_package_order_details(order_id):
    order = FoodPackageOrder.query.get_or_404(order_id)
    
    return jsonify({
        'success': True,
        'order': {
            'id': order.id,
            'user': {
                'name': order.user.name,
                'email': order.user.email,
                'phone': order.user.phone
            },
            'package_type': order.package_type,
            'quantity': order.quantity,
            'visit_date': order.visit_date.strftime('%Y-%m-%d'),
            'total_amount': order.total_amount,
            'status': order.status,
            'payment_status': order.payment_status,
            'created_at': order.created_at.strftime('%Y-%m-%d %H:%M'),
            'qr_code': order.qr_code
        }
    })

@food_bp.route('/confirm-package-payment', methods=['POST'])
@admin_required
def confirm_package_payment():
    data = request.get_json()
    order_id = data.get('order_id')
    
    if not order_id:
        return jsonify({'success': False, 'message': 'Order ID is required'})
    
    order = FoodPackageOrder.query.get(order_id)
    
    if not order:
        return jsonify({'success': False, 'message': 'Order not found'})
    
    order.payment_status = 'completed'
    order.status = 'confirmed'
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Payment confirmed successfully'})

@food_bp.route('/admin/scan-qr')
@admin_required
def scan_qr():
    return render_template('admin/scan_qr.html')

@food_bp.route('/admin/verify-qr', methods=['POST'])
@admin_required
def verify_qr():
    qr_data = request.form.get('qr_data')
    
    try:
        data = json.loads(qr_data)
        
        if 'order_id' in data:
            # Food order QR
            order = FoodOrder.query.get(data['order_id'])
            if order:
                return jsonify({
                    'success': True,
                    'type': 'food_order',
                    'order': {
                        'id': order.id,
                        'user': order.user.name,
                        'restaurant': order.restaurant.name,
                        'total_amount': order.total_amount,
                        'status': order.status,
                        'items': [{
                            'name': item.menu_item.name,
                            'quantity': item.quantity,
                            'price': item.price
                        } for item in order.items]
                    }
                })
        
        elif 'package_order_id' in data:
            # Food package QR
            order = FoodPackageOrder.query.get(data['package_order_id'])
            if order:
                return jsonify({
                    'success': True,
                    'type': 'food_package',
                    'order': {
                        'id': order.id,
                        'user': order.user.name,
                        'package_type': order.package_type,
                        'quantity': order.quantity,
                        'visit_date': order.visit_date.isoformat(),
                        'total_amount': order.total_amount,
                        'status': order.status
                    }
                })
        
        return jsonify({'success': False, 'message': 'Invalid QR code'})
    
    except json.JSONDecodeError:
        return jsonify({'success': False, 'message': 'Invalid QR code data'})