from flask import Blueprint, render_template, request, flash, redirect, url_for, session
from app import db
from app.models import Contact, Newsletter, Booking, User, Ride, Event, BlogPost, FoodOrder
from app.utils.helpers import admin_required
import os
import uuid
from werkzeug.utils import secure_filename
from flask import current_app
from datetime import datetime
from app.models import Restaurant, MenuItem
import uuid
from werkzeug.utils import secure_filename

# Add these constants for file uploads
FOOD_UPLOAD_FOLDER = 'static/images/food'
ALLOWED_FOOD_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
# Add these constants at the top of the file
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
UPLOAD_FOLDER = 'static/images/rides'

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
           
def allowed_food_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_FOOD_EXTENSIONS
           
admin_bp = Blueprint('admin', __name__)

@admin_bp.before_request
@admin_required
def require_admin():
    # This will run before each request to check if user is admin
    pass

@admin_bp.route('/')
def dashboard():
    # Get statistics for dashboard
    total_bookings = Booking.query.count()
    pending_bookings = Booking.query.filter_by(status='pending').count()
    total_contacts = Contact.query.count()
    unread_contacts = Contact.query.filter_by(is_read=False).count()
    total_subscribers = Newsletter.query.filter_by(is_active=True).count()
    
    recent_bookings = Booking.query.order_by(
        Booking.date_created.desc()
    ).limit(5).all()
    
    return render_template('admin/dashboard.html',
                         total_bookings=total_bookings,
                         pending_bookings=pending_bookings,
                         total_contacts=total_contacts,
                         unread_contacts=unread_contacts,
                         total_subscribers=total_subscribers,
                         recent_bookings=recent_bookings)

@admin_bp.route('/bookings')
def bookings():
    all_bookings = Booking.query.order_by(Booking.date_created.desc()).all()
    return render_template('admin/bookings.html', bookings=all_bookings)

@admin_bp.route('/contacts')
def contacts():
    all_contacts = Contact.query.order_by(Contact.date_created.desc()).all()
    return render_template('admin/contacts.html', contacts=all_contacts)

@admin_bp.route('/contact/<int:contact_id>/read')
def mark_contact_read(contact_id):
    contact = Contact.query.get_or_404(contact_id)
    contact.is_read = True
    db.session.commit()
    flash('Contact marked as read.', 'success')
    return redirect(url_for('admin.contacts'))

@admin_bp.route('/rides')
def manage_rides():
    all_rides = Ride.query.all()
    return render_template('admin/rides.html', rides=all_rides)

@admin_bp.route('/rides/add', methods=['GET', 'POST'])
def add_ride():
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        category = request.form['category']
        min_height = request.form.get('min_height')
        is_active = 'is_active' in request.form
        intensity = request.form.get('intensity', type=int)
        duration = request.form.get('duration', type=int)
        min_riders = request.form.get('min_riders', type=int, default=1)
        is_new = 'is_new' in request.form
        is_popular = 'is_popular' in request.form

        # Handle file upload
        image_url = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                # Generate unique filename
                unique_filename = f"{uuid.uuid4().hex}_{filename}"
                file_path = os.path.join(current_app.root_path, UPLOAD_FOLDER, unique_filename)
                os.makedirs(os.path.dirname(file_path), exist_ok=True)
                file.save(file_path)
                image_url = unique_filename

        new_ride = Ride(
            name=name,
            description=description,
            category=category,
            min_height=min_height,
            image_url=image_url,
            is_active=is_active,
            intensity=intensity,
            duration=duration,
            min_riders=min_riders,
            is_new=is_new,
            is_popular=is_popular
        )
        try:
            db.session.add(new_ride)
            db.session.commit()
            flash('Ride added successfully!', 'success')
            return redirect(url_for('admin.manage_rides'))
        except Exception as e:
            db.session.rollback()
            flash('Error adding ride. Please try again.', 'danger')
    return render_template('admin/add_ride.html')

@admin_bp.route('/rides/edit/<int:ride_id>', methods=['GET', 'POST'])
def edit_ride(ride_id):
    ride = Ride.query.get_or_404(ride_id)
    
    if request.method == 'POST':
        ride.name = request.form['name']
        ride.description = request.form['description']
        ride.category = request.form['category']
        ride.min_height = request.form.get('min_height')
        ride.is_active = 'is_active' in request.form
        ride.intensity = request.form.get('intensity', type=int)
        ride.duration = request.form.get('duration', type=int)
        ride.min_riders = request.form.get('min_riders', type=int, default=1)
        ride.is_new = 'is_new' in request.form
        ride.is_popular = 'is_popular' in request.form
        
        # Handle file upload
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_file(file.filename):
                # Delete old image if exists
                if ride.image_url:
                    old_image_path = os.path.join(current_app.root_path, UPLOAD_FOLDER, ride.image_url)
                    if os.path.exists(old_image_path):
                        os.remove(old_image_path)
                
                # Save new image
                filename = secure_filename(file.filename)
                unique_filename = f"{uuid.uuid4().hex}_{filename}"
                file_path = os.path.join(current_app.root_path, UPLOAD_FOLDER, unique_filename)
                file.save(file_path)
                ride.image_url = unique_filename
        
        try:
            db.session.commit()
            flash('Ride updated successfully!', 'success')
            return redirect(url_for('admin.manage_rides'))
        except Exception as e:
            db.session.rollback()
            flash('Error updating ride. Please try again.', 'danger')
    
    return render_template('admin/edit_ride.html', ride=ride)

@admin_bp.route('/rides/delete/<int:ride_id>')
def delete_ride(ride_id):
    ride = Ride.query.get_or_404(ride_id)
    
    # Delete associated image
    if ride.image_url:
        image_path = os.path.join(current_app.root_path, UPLOAD_FOLDER, ride.image_url)
        if os.path.exists(image_path):
            os.remove(image_path)
    
    try:
        db.session.delete(ride)
        db.session.commit()
        flash('Ride deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error deleting ride. Please try again.', 'danger')
    
    return redirect(url_for('admin.manage_rides'))

@admin_bp.route('/blog')
def manage_blog():
    all_posts = BlogPost.query.order_by(BlogPost.published_date.desc()).all()
    return render_template('admin/blog.html', posts=all_posts)

@admin_bp.route('/blog/add', methods=['GET', 'POST'])
def add_blog_post():
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        excerpt = request.form.get('excerpt', '')
        author = request.form.get('author', '')
        category = request.form.get('category', '')
        is_published = 'is_published' in request.form
        slug = request.form.get('slug', '').lower().replace(' ', '-')
        
        # Handle file upload
        image_url = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                unique_filename = f"{uuid.uuid4().hex}_{filename}"
                file_path = os.path.join(current_app.root_path, 'static/images/blog', unique_filename)
                os.makedirs(os.path.dirname(file_path), exist_ok=True)
                file.save(file_path)
                image_url = unique_filename
        
        # Generate slug if not provided
        if not slug:
            base_slug = slugify(title)
            slug = base_slug
            counter = 1
            while BlogPost.query.filter_by(slug=slug).first():
                slug = f"{base_slug}-{counter}"
                counter += 1
        
        new_post = BlogPost(
            title=title,
            content=content,
            excerpt=excerpt,
            author=author,
            category=category,
            image_url=image_url,
            is_published=is_published,
            slug=slug
        )
        
        try:
            db.session.add(new_post)
            db.session.commit()
            flash('Blog post added successfully!', 'success')
            return redirect(url_for('admin.manage_blog'))
        except Exception as e:
            db.session.rollback()
            flash('Error adding blog post. Please try again.', 'danger')
    
    return render_template('admin/add_blog_post.html')

@admin_bp.route('/blog/edit/<int:post_id>', methods=['GET', 'POST'])
def edit_blog_post(post_id):
    post = BlogPost.query.get_or_404(post_id)
    
    if request.method == 'POST':
        post.title = request.form['title']
        post.content = request.form['content']
        post.excerpt = request.form.get('excerpt', '')
        post.author = request.form.get('author', '')
        post.category = request.form.get('category', '')
        post.is_published = 'is_published' in request.form
        slug = request.form.get('slug', '').lower().replace(' ', '-')
        
        # Only update slug if it's different
        if slug and slug != post.slug:
            # Check if slug already exists
            existing = BlogPost.query.filter_by(slug=slug).first()
            if existing and existing.id != post.id:
                flash('Slug already exists. Please choose a different one.', 'danger')
                return render_template('admin/edit_blog_post.html', post=post)
            post.slug = slug
        
        # Handle file upload
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_file(file.filename):
                # Delete old image if exists
                if post.image_url:
                    old_image_path = os.path.join(current_app.root_path, 'static/images/blog', post.image_url)
                    if os.path.exists(old_image_path):
                        os.remove(old_image_path)
                
                # Save new image
                filename = secure_filename(file.filename)
                unique_filename = f"{uuid.uuid4().hex}_{filename}"
                file_path = os.path.join(current_app.root_path, 'static/images/blog', unique_filename)
                file.save(file_path)
                post.image_url = unique_filename
        
        try:
            db.session.commit()
            flash('Blog post updated successfully!', 'success')
            return redirect(url_for('admin.manage_blog'))
        except Exception as e:
            db.session.rollback()
            flash('Error updating blog post. Please try again.', 'danger')
    
    return render_template('admin/edit_blog_post.html', post=post)

@admin_bp.route('/blog/delete/<int:post_id>')
def delete_blog_post(post_id):
    post = BlogPost.query.get_or_404(post_id)
    
    # Delete associated image
    if post.image_url:
        image_path = os.path.join(current_app.root_path, 'static/images/blog', post.image_url)
        if os.path.exists(image_path):
            os.remove(image_path)
    
    try:
        db.session.delete(post)
        db.session.commit()
        flash('Blog post deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error deleting blog post. Please try again.', 'danger')
    
    return redirect(url_for('admin.manage_blog'))

@admin_bp.route('/news')
def manage_news():
    all_news = Event.query.order_by(Event.event_date.desc()).all()
    return render_template('admin/news.html', news=all_news)

@admin_bp.route('/news/add', methods=['GET', 'POST'])
def add_news():
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        event_date = request.form.get('event_date')
        start_time = request.form.get('start_time')
        end_time = request.form.get('end_time')
        is_active = 'is_active' in request.form
        
        # Handle file upload
        image_url = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                unique_filename = f"{uuid.uuid4().hex}_{filename}"
                file_path = os.path.join(current_app.root_path, 'static/images/news', unique_filename)
                os.makedirs(os.path.dirname(file_path), exist_ok=True)
                file.save(file_path)
                image_url = unique_filename
        
        # Convert date and time strings to appropriate formats
        event_date_obj = datetime.strptime(event_date, '%Y-%m-%d').date() if event_date else None
        start_time_obj = datetime.strptime(start_time, '%H:%M').time() if start_time else None
        end_time_obj = datetime.strptime(end_time, '%H:%M').time() if end_time else None
        
        new_news = Event(
            title=title,
            description=description,
            event_date=event_date_obj,
            start_time=start_time_obj,
            end_time=end_time_obj,
            image_url=image_url,
            is_active=is_active
        )
        
        try:
            db.session.add(new_news)
            db.session.commit()
            flash('News item added successfully!', 'success')
            return redirect(url_for('admin.manage_news'))
        except Exception as e:
            db.session.rollback()
            flash('Error adding news item. Please try again.', 'danger')
    
    return render_template('admin/add_news.html')

@admin_bp.route('/news/edit/<int:news_id>', methods=['GET', 'POST'])
def edit_news(news_id):
    news_item = Event.query.get_or_404(news_id)
    
    if request.method == 'POST':
        news_item.title = request.form['title']
        news_item.description = request.form['description']
        event_date = request.form.get('event_date')
        start_time = request.form.get('start_time')
        end_time = request.form.get('end_time')
        news_item.is_active = 'is_active' in request.form
        
        # Convert date and time strings to appropriate formats
        if event_date:
            news_item.event_date = datetime.strptime(event_date, '%Y-%m-%d').date()
        if start_time:
            news_item.start_time = datetime.strptime(start_time, '%H:%M').time()
        if end_time:
            news_item.end_time = datetime.strptime(end_time, '%H:%M').time()
        
        # Handle file upload
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_file(file.filename):
                # Delete old image if exists
                if news_item.image_url:
                    old_image_path = os.path.join(current_app.root_path, 'static/images/news', news_item.image_url)
                    if os.path.exists(old_image_path):
                        os.remove(old_image_path)
                
                # Save new image
                filename = secure_filename(file.filename)
                unique_filename = f"{uuid.uuid4().hex}_{filename}"
                file_path = os.path.join(current_app.root_path, 'static/images/news', unique_filename)
                file.save(file_path)
                news_item.image_url = unique_filename
        
        try:
            db.session.commit()
            flash('News item updated successfully!', 'success')
            return redirect(url_for('admin.manage_news'))
        except Exception as e:
            db.session.rollback()
            flash('Error updating news item. Please try again.', 'danger')
    
    return render_template('admin/edit_news.html', news_item=news_item)

@admin_bp.route('/news/delete/<int:news_id>')
def delete_news(news_id):
    news_item = Event.query.get_or_404(news_id)
    
    # Delete associated image
    if news_item.image_url:
        image_path = os.path.join(current_app.root_path, 'static/images/news', news_item.image_url)
        if os.path.exists(image_path):
            os.remove(image_path)
    
    try:
        db.session.delete(news_item)
        db.session.commit()
        flash('News item deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error deleting news item. Please try again.', 'danger')
    
    return redirect(url_for('admin.manage_news'))

@admin_bp.route('/food')
@admin_required
def manage_food():
    restaurants = Restaurant.query.all()
    return render_template('admin/food.html', restaurants=restaurants)

@admin_bp.route('/food/restaurant/add', methods=['GET', 'POST'])
@admin_required
def add_restaurant():
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        cuisine_type = request.form['cuisine_type']
        price_range = request.form['price_range']
        opening_time = request.form.get('opening_time')
        closing_time = request.form.get('closing_time')
        location = request.form.get('location')
        accepts_reservations = 'accepts_reservations' in request.form
        is_active = 'is_active' in request.form

        # Handle file upload
        image_url = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_food_file(file.filename):
                filename = secure_filename(file.filename)
                unique_filename = f"{uuid.uuid4().hex}_{filename}"
                file_path = os.path.join(current_app.root_path, FOOD_UPLOAD_FOLDER, unique_filename)
                os.makedirs(os.path.dirname(file_path), exist_ok=True)
                file.save(file_path)
                image_url = unique_filename

        new_restaurant = Restaurant(
            name=name,
            description=description,
            cuisine_type=cuisine_type,
            price_range=price_range,
            opening_time=datetime.strptime(opening_time, '%H:%M').time() if opening_time else None,
            closing_time=datetime.strptime(closing_time, '%H:%M').time() if closing_time else None,
            location=location,
            image_url=image_url,
            accepts_reservations=accepts_reservations,
            is_active=is_active
        )

        try:
            db.session.add(new_restaurant)
            db.session.commit()
            flash('Restaurant added successfully!', 'success')
            return redirect(url_for('admin.manage_food'))
        except Exception as e:
            db.session.rollback()
            flash('Error adding restaurant. Please try again.', 'danger')

    return render_template('admin/add_restaurant.html')

@admin_bp.route('/food/restaurant/edit/<int:restaurant_id>', methods=['GET', 'POST'])
@admin_required
def edit_restaurant(restaurant_id):
    restaurant = Restaurant.query.get_or_404(restaurant_id)
    
    if request.method == 'POST':
        restaurant.name = request.form['name']
        restaurant.description = request.form['description']
        restaurant.cuisine_type = request.form['cuisine_type']
        restaurant.price_range = request.form['price_range']
        opening_time = request.form.get('opening_time')
        closing_time = request.form.get('closing_time')
        restaurant.location = request.form.get('location')
        restaurant.accepts_reservations = 'accepts_reservations' in request.form
        restaurant.is_active = 'is_active' in request.form
        
        if opening_time:
            restaurant.opening_time = datetime.strptime(opening_time, '%H:%M').time()
        if closing_time:
            restaurant.closing_time = datetime.strptime(closing_time, '%H:%M').time()
        
        # Handle file upload
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_food_file(file.filename):
                # Delete old image if exists
                if restaurant.image_url:
                    old_image_path = os.path.join(current_app.root_path, FOOD_UPLOAD_FOLDER, restaurant.image_url)
                    if os.path.exists(old_image_path):
                        os.remove(old_image_path)
                
                # Save new image
                filename = secure_filename(file.filename)
                unique_filename = f"{uuid.uuid4().hex}_{filename}"
                file_path = os.path.join(current_app.root_path, FOOD_UPLOAD_FOLDER, unique_filename)
                file.save(file_path)
                restaurant.image_url = unique_filename
        
        try:
            db.session.commit()
            flash('Restaurant updated successfully!', 'success')
            return redirect(url_for('admin.manage_food'))
        except Exception as e:
            db.session.rollback()
            flash('Error updating restaurant. Please try again.', 'danger')
    
    return render_template('admin/edit_restaurant.html', restaurant=restaurant)

@admin_bp.route('/food/restaurant/delete/<int:restaurant_id>')
@admin_required
def delete_restaurant(restaurant_id):
    restaurant = Restaurant.query.get_or_404(restaurant_id)
    
    # Delete associated image
    if restaurant.image_url:
        image_path = os.path.join(current_app.root_path, FOOD_UPLOAD_FOLDER, restaurant.image_url)
        if os.path.exists(image_path):
            os.remove(image_path)
    
    # Delete associated menu items
    MenuItem.query.filter_by(restaurant_id=restaurant_id).delete()
    
    try:
        db.session.delete(restaurant)
        db.session.commit()
        flash('Restaurant deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error deleting restaurant. Please try again.', 'danger')
    
    return redirect(url_for('admin.manage_food'))

@admin_bp.route('/food/menu/<int:restaurant_id>')
@admin_required
def manage_menu(restaurant_id):
    restaurant = Restaurant.query.get_or_404(restaurant_id)
    menu_items = MenuItem.query.filter_by(restaurant_id=restaurant_id).all()
    return render_template('admin/menu.html', restaurant=restaurant, menu_items=menu_items)

@admin_bp.route('/food/menu/add/<int:restaurant_id>', methods=['GET', 'POST'])
@admin_required
def add_menu_item(restaurant_id):
    restaurant = Restaurant.query.get_or_404(restaurant_id)
    
    if request.method == 'POST':
        name = request.form['name']
        description = request.form.get('description', '')
        price = request.form['price']
        category = request.form['category']
        is_vegetarian = 'is_vegetarian' in request.form
        is_vegan = 'is_vegan' in request.form
        is_gluten_free = 'is_gluten_free' in request.form
        is_available = 'is_available' in request.form

        # Handle file upload
        image_url = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_food_file(file.filename):
                filename = secure_filename(file.filename)
                unique_filename = f"{uuid.uuid4().hex}_{filename}"
                file_path = os.path.join(current_app.root_path, FOOD_UPLOAD_FOLDER, unique_filename)
                os.makedirs(os.path.dirname(file_path), exist_ok=True)
                file.save(file_path)
                image_url = unique_filename

        new_item = MenuItem(
            restaurant_id=restaurant_id,
            name=name,
            description=description,
            price=price,
            category=category,
            is_vegetarian=is_vegetarian,
            is_vegan=is_vegan,
            is_gluten_free=is_gluten_free,
            is_available=is_available,
            image_url=image_url
        )

        try:
            db.session.add(new_item)
            db.session.commit()
            flash('Menu item added successfully!', 'success')
            return redirect(url_for('admin.manage_menu', restaurant_id=restaurant_id))
        except Exception as e:
            db.session.rollback()
            flash('Error adding menu item. Please try again.', 'danger')

    return render_template('admin/add_menu_item.html', restaurant=restaurant)

@admin_bp.route('/food/menu/edit/<int:item_id>', methods=['GET', 'POST'])
@admin_required
def edit_menu_item(item_id):
    menu_item = MenuItem.query.get_or_404(item_id)
    restaurant = Restaurant.query.get_or_404(menu_item.restaurant_id)
    
    if request.method == 'POST':
        menu_item.name = request.form['name']
        menu_item.description = request.form.get('description', '')
        menu_item.price = request.form['price']
        menu_item.category = request.form['category']
        menu_item.is_vegetarian = 'is_vegetarian' in request.form
        menu_item.is_vegan = 'is_vegan' in request.form
        menu_item.is_gluten_free = 'is_gluten_free' in request.form
        menu_item.is_available = 'is_available' in request.form
        
        # Handle file upload
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_food_file(file.filename):
                # Delete old image if exists
                if menu_item.image_url:
                    old_image_path = os.path.join(current_app.root_path, FOOD_UPLOAD_FOLDER, menu_item.image_url)
                    if os.path.exists(old_image_path):
                        os.remove(old_image_path)
                
                # Save new image
                filename = secure_filename(file.filename)
                unique_filename = f"{uuid.uuid4().hex}_{filename}"
                file_path = os.path.join(current_app.root_path, FOOD_UPLOAD_FOLDER, unique_filename)
                file.save(file_path)
                menu_item.image_url = unique_filename
        
        try:
            db.session.commit()
            flash('Menu item updated successfully!', 'success')
            return redirect(url_for('admin.manage_menu', restaurant_id=menu_item.restaurant_id))
        except Exception as e:
            db.session.rollback()
            flash('Error updating menu item. Please try again.', 'danger')
    
    return render_template('admin/edit_menu_item.html', menu_item=menu_item, restaurant=restaurant)

@admin_bp.route('/food/menu/delete/<int:item_id>')
@admin_required
def delete_menu_item(item_id):
    menu_item = MenuItem.query.get_or_404(item_id)
    restaurant_id = menu_item.restaurant_id
    
    # Delete associated image
    if menu_item.image_url:
        image_path = os.path.join(current_app.root_path, FOOD_UPLOAD_FOLDER, menu_item.image_url)
        if os.path.exists(image_path):
            os.remove(image_path)
    
    try:
        db.session.delete(menu_item)
        db.session.commit()
        flash('Menu item deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error deleting menu item. Please try again.', 'danger')
    
    return redirect(url_for('admin.manage_menu', restaurant_id=restaurant_id))

@admin_bp.route('/food/order/<int:order_id>/details')
@admin_required
def get_order_details(order_id):
    order = FoodOrder.query.get_or_404(order_id)
    
    # Format order items for JSON response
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
        'order': {
            'id': order.id,
            'user': {
                'name': order.user.name,
                'email': order.user.email,
                'phone': order.user.phone
            },
            'restaurant': {
                'name': order.restaurant.name
            },
            'order_type': order.order_type,
            'total_amount': order.total_amount,
            'status': order.status,
            'payment_status': order.payment_status,
            'special_instructions': order.special_instructions,
            'items': items
        }
    })

@admin_bp.route('/food/tables')
@admin_required
def manage_tables():
    restaurants = Restaurant.query.all()
    return render_template('admin/tables.html', restaurants=restaurants)

@admin_bp.route('/food/tables/add', methods=['GET', 'POST'])
@admin_required
def add_table():
    if request.method == 'POST':
        restaurant_id = request.form['restaurant_id']
        table_number = request.form['table_number']
        table_type = request.form['table_type']
        max_capacity = request.form['max_capacity']
        
        # Check if table number already exists for this restaurant
        existing_table = RestaurantTable.query.filter_by(
            restaurant_id=restaurant_id,
            table_number=table_number
        ).first()
        
        if existing_table:
            flash('Table number already exists for this restaurant', 'danger')
            return redirect(url_for('admin.add_table'))
        
        new_table = RestaurantTable(
            restaurant_id=restaurant_id,
            table_number=table_number,
            table_type=table_type,
            max_capacity=max_capacity
        )
        
        try:
            db.session.add(new_table)
            db.session.commit()
            flash('Table added successfully!', 'success')
            return redirect(url_for('admin.manage_tables'))
        except Exception as e:
            db.session.rollback()
            flash('Error adding table. Please try again.', 'danger')
    
    restaurants = Restaurant.query.all()
    return render_template('admin/add_table.html', restaurants=restaurants)

@admin_bp.route('/food/reservations')
@admin_required
def manage_reservations():
    reservations = TableReservation.query.order_by(
        TableReservation.reservation_date.desc(),
        TableReservation.reservation_time.desc()
    ).all()
    return render_template('admin/reservations.html', reservations=reservations)

@admin_bp.route('/food/payments')
@admin_required
def food_payments():
    # Get orders with pending payment status
    pending_orders = FoodOrder.query.filter_by(payment_status='pending').order_by(
        FoodOrder.order_date.desc()
    ).all()
    
    return render_template('admin/food_payments.html', pending_orders=pending_orders)