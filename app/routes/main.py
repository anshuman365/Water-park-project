from flask import Blueprint, render_template, request, flash, redirect, url_for, session, jsonify
from app import db
from app.models import Contact, Newsletter, Ride, Event, BlogPost, User, Booking, MenuItem, Restaurant
from app.utils.helpers import generate_csrf_token

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    # Get featured rides
    featured_rides = Ride.query.filter_by(is_active=True).limit(3).all()
    
    # Get upcoming events
    upcoming_events = Event.query.filter(
        Event.is_active == True
    ).order_by(Event.event_date.asc()).limit(3).all()
    
    # Get latest blog posts
    blog_posts = BlogPost.query.filter_by(is_published=True).order_by(
        BlogPost.published_date.desc()
    ).limit(3).all()
    
    return render_template('index.html', 
                         featured_rides=featured_rides,
                         upcoming_events=upcoming_events,
                         blog_posts=blog_posts)

@main_bp.route('/about')
def about():
    return render_template('about.html')

# main.py - update the rides route
@main_bp.route('/rides')
def rides():
    # Get all active rides, categorized
    thrill_rides = Ride.query.filter_by(category='thrill', is_active=True).all()
    family_rides = Ride.query.filter_by(category='family', is_active=True).all()
    kids_rides = Ride.query.filter_by(category='kids', is_active=True).all()
    relaxation_rides = Ride.query.filter_by(category='relaxation', is_active=True).all()
    wave_pool_rides = Ride.query.filter_by(category='wave_pool', is_active=True).all()
    lazy_river_rides = Ride.query.filter_by(category='lazy_river', is_active=True).all()
    water_play_rides = Ride.query.filter_by(category='water_play', is_active=True).all()
    
    return render_template('rides.html', 
                         thrill_rides=thrill_rides,
                         family_rides=family_rides,
                         kids_rides=kids_rides,
                         relaxation_rides=relaxation_rides,
                         wave_pool_rides=wave_pool_rides,
                         lazy_river_rides=lazy_river_rides,
                         water_play_rides=water_play_rides)

@main_bp.route('/ride/<int:ride_id>')
def get_ride(ride_id):
    ride = Ride.query.get_or_404(ride_id)
    return jsonify({
        'name': ride.name,
        'description': ride.description,
        'category': ride.category,
        'min_height': ride.min_height,
        'image_url': ride.image_url,
        'intensity': ride.intensity,
        'duration': ride.duration,
        'min_riders': ride.min_riders
    })

@main_bp.route('/food')
def food():
    # Get all active restaurants
    restaurants = Restaurant.query.filter_by(is_active=True).all()
    
    # Get featured dishes (you might want to create a field in MenuItem for this)
    featured_dishes = MenuItem.query.filter_by(is_featured=True, is_available=True).limit(3).all()
    
    # Get today's special
    todays_special = MenuItem.query.filter_by(is_todays_special=True, is_available=True).first()
    
    # If no today's special is set, use a default
    if not todays_special:
        todays_special = {
            'name': 'Tropical Wave Platter',
            'description': 'A delicious combination of grilled seafood, fresh tropical fruits, and coconut rice. Served with our signature mango salsa.',
            'price': 899,
            'image_url': 'sea_food.jpg',
            'restaurant_names': 'Wave Restaurant and Coastal Grill'
        }
    
    # Food packages (you might want to create a FoodPackage model for this)
    food_packages = [
        {
            'id': 'basic',
            'name': 'Basic Meal Package',
            'price': 499,
            'description': 'One main course + one drink',
            'features': [
                'Choice of 5 main courses',
                'Soft drink or juice',
                'Available at all restaurants'
            ],
            'icon': 'fa-utensils',
            'is_popular': False
        },
        {
            'id': 'family',
            'name': 'Family Meal Package',
            'price': 1499,
            'description': 'Four main courses + four drinks + one dessert',
            'features': [
                'Choice of 8 main courses',
                'Four drinks of choice',
                'One dessert to share',
                '10% discount on additional orders'
            ],
            'icon': 'fa-users',
            'is_popular': True
        },
        {
            'id': 'refill',
            'name': 'Unlimited Refills',
            'price': 299,
            'description': 'Unlimited soft drinks throughout your visit',
            'features': [
                'Unlimited fountain drinks',
                'Refill at any location',
                'Souvenir cup included',
                'Ice refills available'
            ],
            'icon': 'fa-glass-whiskey',
            'is_popular': False
        }
    ]
    
    return render_template('food.html', 
                         restaurants=restaurants,
                         featured_dishes=featured_dishes,
                         todays_special=todays_special,
                         food_packages=food_packages)

@main_bp.route('/events')
def events():
    all_events = Event.query.filter_by(is_active=True).order_by(
        Event.event_date.asc()
    ).all()
    return render_template('events.html', events=all_events)

@main_bp.route('/membership')
def membership():
    return render_template('membership.html')

@main_bp.route('/safety')
def safety():
    return render_template('safety.html')

@main_bp.route('/gallery')
def gallery():
    return render_template('gallery.html')

@main_bp.route('/plan-visit')
def plan_visit():
    return render_template('plan_visit.html')

# main.py - update news route
@main_bp.route('/news')
def news():
    all_news = Event.query.filter_by(is_active=True).order_by(
        Event.event_date.desc()
    ).all()
    return render_template('news.html', news_items=all_news)

# main.py - update blog route
@main_bp.route('/blog')
def blog():
    page = request.args.get('page', 1, type=int)
    per_page = 6
    
    # Get all published posts with pagination
    pagination = BlogPost.query.filter_by(is_published=True).order_by(
        BlogPost.published_date.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    posts = pagination.items
    
    # Get categories for sidebar
    categories = db.session.query(BlogPost.category).filter(
        BlogPost.is_published == True,
        BlogPost.category != None
    ).distinct().all()
    
    categories = [cat[0] for cat in categories if cat[0]]
    
    return render_template('blog.html', posts=posts, pagination=pagination, categories=categories,BlogPost=BlogPost)

@main_bp.route('/blog/category/<category>')
def blog_category(category):
    page = request.args.get('page', 1, type=int)
    per_page = 6
    
    # Get posts by category with pagination
    pagination = BlogPost.query.filter_by(
        category=category, 
        is_published=True
    ).order_by(
        BlogPost.published_date.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    posts = pagination.items
    
    # Get categories for sidebar
    categories = db.session.query(BlogPost.category).filter(
        BlogPost.is_published == True,
        BlogPost.category != None
    ).distinct().all()
    
    categories = [cat[0] for cat in categories if cat[0]]
    
    return render_template('blog.html', posts=posts, pagination=pagination, categories=categories, current_category=category, BlogPost=BlogPost)

@main_bp.route('/blog/<slug>')
def blog_post(slug):
    post = BlogPost.query.filter_by(slug=slug, is_published=True).first_or_404()
    return render_template('blog_post.html', post=post)

@main_bp.route('/careers')
def careers():
    return render_template('careers.html')

@main_bp.route('/faq')
def faq():
    return render_template('faq.html')

@main_bp.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form.get('phone', '')
        subject = request.form.get('subject', '')
        message = request.form['message']
        
        
        # Create new contact entry
        new_contact = Contact(
            name=name, 
            email=email, 
            phone=phone, 
            subject=subject, 
            message=message
        )
        
        try:
            db.session.add(new_contact)
            db.session.commit()
            
            # Send confirmation email (would be implemented in email_service)
            # send_contact_confirmation(email, name)
            
            flash('Your message has been sent successfully! We will get back to you soon.', 'success')
        except Exception as e:
            db.session.rollback()
            flash('There was an error sending your message. Please try again.', 'danger')
            
        return redirect(url_for('main.contact'))
    
    # For GET requests, generate a CSRF token
    #csrf_token = generate_csrf_token('contact')
    return render_template('contact.html')

@main_bp.route('/merchandise')
def merchandise():
    return render_template('merchandise.html')

@main_bp.route('/testimonials')
def testimonials():
    return render_template('testimonials.html')

@main_bp.route('/csr')
def csr():
    return render_template('csr.html')

@main_bp.route('/subscribe', methods=['POST'])
def subscribe():
    if request.method == 'POST':
        email = request.form['email']
        
        # Validate email
        if not email or '@' not in email:
            flash('Please enter a valid email address.', 'danger')
            return redirect(request.referrer or url_for('main.index'))
        
        # Check if email already exists
        existing = Newsletter.query.filter_by(email=email).first()
        if existing:
            if existing.is_active:
                flash('This email is already subscribed to our newsletter.', 'info')
            else:
                existing.is_active = True
                db.session.commit()
                flash('You have been resubscribed to our newsletter!', 'success')
        else:
            new_subscriber = Newsletter(email=email)
            try:
                db.session.add(new_subscriber)
                db.session.commit()
                
                # Send welcome email (would be implemented in email_service)
                # send_welcome_email(email)
                
                flash('You have successfully subscribed to our newsletter!', 'success')
            except Exception as e:
                db.session.rollback()
                flash('There was an error with your subscription. Please try again.', 'danger')
                
    return redirect(request.referrer or url_for('main.index'))

@main_bp.route('/profile')
def profile():
    if 'user_id' not in session:
        flash('Please log in to view your profile.', 'warning')
        return redirect(url_for('auth.login'))
    
    # Get user details
    user = User.query.get(session['user_id'])
    return render_template('profile.html', user=user)

@main_bp.route('/my-bookings')
def my_bookings():
    if 'user_id' not in session:
        flash('Please log in to view your bookings.', 'warning')
        return redirect(url_for('auth.login'))
    
    # Get user's bookings
    bookings = Booking.query.filter_by(user_id=session['user_id']).order_by(
        Booking.date_created.desc()
    ).all()
    
    return render_template('my_bookings.html', bookings=bookings)