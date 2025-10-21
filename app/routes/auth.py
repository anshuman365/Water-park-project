from flask import Blueprint, render_template, request, flash, redirect, url_for, session
from app import db
from app.models import User

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        name = request.form['name']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        phone = request.form.get('phone', '')
        
        # Validation
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered. Please login instead.', 'warning')
            return redirect(url_for('auth.login'))
        
        # Create new user
        new_user = User(email=email, name=name, phone=phone)
        new_user.set_password(password)
        
        try:
            db.session.add(new_user)
            db.session.commit()
            
            # Log the user in
            session['user_id'] = new_user.id
            session['user_email'] = new_user.email
            session['user_name'] = new_user.name
            
            # Check if there's a pending booking
            pending_booking = session.get('pending_booking')
            if pending_booking:
                session.pop('pending_booking')
                return redirect(url_for('booking.book_tickets'))
            
            flash('Registration successful! You are now logged in.', 'success')
            return redirect(url_for('main.index'))
            
        except Exception as e:
            db.session.rollback()
            flash('There was an error creating your account. Please try again.', 'danger')
    
    return render_template('auth/register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            # Log the user in
            session['user_id'] = user.id
            session['user_email'] = user.email
            session['user_name'] = user.name
            
            # Check if there's a pending booking
            pending_booking = session.get('pending_booking')
            if pending_booking:
                session.pop('pending_booking')
                return redirect(url_for('booking.book_tickets'))
            
            flash('Login successful!', 'success')
            return redirect(url_for('main.index'))
        else:
            flash('Invalid email or password.', 'danger')
    
    return render_template('auth/login.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.index'))