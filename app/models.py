from app import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

class Contact(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(15))
    subject = db.Column(db.String(200))
    message = db.Column(db.Text, nullable=False)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)

class Newsletter(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), nullable=False, unique=True)
    date_subscribed = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(15))
    date_joined = db.Column(db.DateTime, default=datetime.utcnow)
    is_admin = db.Column(db.Boolean, default=False)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    ticket_type = db.Column(db.String(50), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    visit_date = db.Column(db.Date, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, confirmed, cancelled
    booking_reference = db.Column(db.String(20), unique=True)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    payment_id = db.Column(db.String(100))
    payment_status = db.Column(db.String(20), default='pending')  # pending, completed, failed
    # Relationship
    user = db.relationship('User', backref=db.backref('bookings', lazy=True))

class Ride(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(50))  # thrill, family, kids, relaxation, wave_pool, lazy_river, water_play
    min_height = db.Column(db.Integer)  # in cm
    image_url = db.Column(db.String(200))
    is_active = db.Column(db.Boolean, default=True)
    # New fields
    intensity = db.Column(db.Integer, default=3)  # 1-5 scale
    duration = db.Column(db.Integer)  # in minutes
    min_riders = db.Column(db.Integer, default=1)  # minimum number of riders
    is_new = db.Column(db.Boolean, default=False)
    is_popular = db.Column(db.Boolean, default=False)

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    event_date = db.Column(db.Date)
    start_time = db.Column(db.Time)
    end_time = db.Column(db.Time)
    image_url = db.Column(db.String(200))
    is_active = db.Column(db.Boolean, default=True)

class BlogPost(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    excerpt = db.Column(db.Text)
    author = db.Column(db.String(100))
    category = db.Column(db.String(50))  # New field for categories
    published_date = db.Column(db.DateTime, default=datetime.utcnow)
    image_url = db.Column(db.String(200))
    is_published = db.Column(db.Boolean, default=False)
    slug = db.Column(db.String(200), unique=True)

class Restaurant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    cuisine_type = db.Column(db.String(50))
    price_range = db.Column(db.String(10))  # ₹, ₹₹, ₹₹₹
    opening_time = db.Column(db.Time)
    closing_time = db.Column(db.Time)
    location = db.Column(db.String(100))
    image_url = db.Column(db.String(200))
    is_active = db.Column(db.Boolean, default=True)
    accepts_reservations = db.Column(db.Boolean, default=False)
    menu_items = db.relationship('MenuItem', backref='restaurant', lazy=True)

class MenuItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant.id'))
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50))  # appetizer, main, dessert, drink, etc.
    is_vegetarian = db.Column(db.Boolean, default=False)
    is_vegan = db.Column(db.Boolean, default=False)
    is_gluten_free = db.Column(db.Boolean, default=False)
    is_available = db.Column(db.Boolean, default=True)
    is_featured = db.Column(db.Boolean, default=False)  # Add this line
    image_url = db.Column(db.String(200))
    is_todays_special = db.Column(db.Boolean, default=False)
    
class TableReservation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant.id'))
    table_id = db.Column(db.Integer, db.ForeignKey('restaurant_table.id'))  # New field
    reservation_date = db.Column(db.Date, nullable=False)
    reservation_time = db.Column(db.Time, nullable=False)
    party_size = db.Column(db.Integer, nullable=False)
    special_requests = db.Column(db.Text)
    status = db.Column(db.String(20), default='confirmed')  # confirmed, cancelled, completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reservation_fee = db.Column(db.Float, default=0.0)  # VIP tables have extra cost
    
    # Relationships
    user = db.relationship('User', backref=db.backref('reservations', lazy=True))
    restaurant = db.relationship('Restaurant', backref=db.backref('reservations', lazy=True))
    table = db.relationship('RestaurantTable', backref=db.backref('reservations', lazy=True))

class FoodOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant.id'))
    order_type = db.Column(db.String(20))  # dine_in, takeaway, delivery
    order_date = db.Column(db.DateTime, default=datetime.utcnow)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, confirmed, preparing, ready, completed, cancelled
    special_instructions = db.Column(db.Text)
    payment_status = db.Column(db.String(20), default='pending')  # pending, completed, failed
    payment_id = db.Column(db.String(100))
    qr_code = db.Column(db.String(200))  # Path to QR code image
    # Relationships
    payment_code = db.Column(db.String(6)) 
    user = db.relationship('User', backref=db.backref('food_orders', lazy=True))
    restaurant = db.relationship('Restaurant', backref=db.backref('orders', lazy=True))
    items = db.relationship('OrderItem', backref='order', lazy=True)

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('food_order.id'))
    menu_item_id = db.Column(db.Integer, db.ForeignKey('menu_item.id'))
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)  # Price at time of order
    special_requests = db.Column(db.Text)
    # Relationship
    menu_item = db.relationship('MenuItem', backref=db.backref('order_items', lazy=True))

class FoodPackageOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    package_type = db.Column(db.String(50), nullable=False)  # basic, family, refill
    quantity = db.Column(db.Integer, nullable=False)
    visit_date = db.Column(db.Date, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, confirmed, used, expired
    payment_status = db.Column(db.String(20), default='pending')  # pending, completed, failed
    payment_id = db.Column(db.String(100))
    qr_code = db.Column(db.String(200))  # Path to QR code image
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # Relationship
    user = db.relationship('User', backref=db.backref('food_package_orders', lazy=True))

class RestaurantTable(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant.id'))
    table_number = db.Column(db.Integer, nullable=False)
    table_type = db.Column(db.String(10), nullable=False)  # 'normal' or 'vip'
    max_capacity = db.Column(db.Integer, nullable=False)
    is_available = db.Column(db.Boolean, default=True)
    
    # Relationship
    restaurant = db.relationship('Restaurant', backref=db.backref('tables', lazy=True))
