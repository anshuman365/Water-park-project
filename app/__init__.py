from flask import Flask, redirect, url_for, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect, generate_csrf
from config import config
from flask_mail import Mail
import logging
import os

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'info'
migrate = Migrate()
csrf = CSRFProtect()
mail = Mail()
logging.basicConfig(level=logging.DEBUG)

# Add user loader function
@login_manager.user_loader
def load_user(user_id):
    from app.models import User
    return User.query.get(int(user_id))

def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    mail.init_app(app)  
    
    blog_image_path = os.path.join(app.root_path, 'static', 'images', 'blog')
    news_image_path = os.path.join(app.root_path, 'static', 'images', 'news')
    food_image_path = os.path.join(app.root_path, 'static', 'images', 'food')
    try:
        os.makedirs(app.instance_path)
        os.makedirs(blog_image_path)
        os.makedirs(news_image_path)
        os.makedirs(food_image_path)
    except OSError:
        pass
    
    # Register blueprints
    from app.routes.main import main_bp
    from app.routes.booking import booking_bp
    from app.routes.auth import auth_bp
    from app.routes.admin import admin_bp
    from app.routes.food import food_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(booking_bp, url_prefix='/booking')
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(food_bp, url_prefix='/food')
    
    # Create database tables
    with app.app_context():
        db.create_all()
    
    return app