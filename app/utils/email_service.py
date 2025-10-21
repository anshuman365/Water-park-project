from flask import current_app, render_template
from flask_mail import Message
from app import mail

def send_email(subject, recipients, html_body):
    """Send an email with the given subject and HTML body"""
    try:
        msg = Message(
            subject=subject,
            recipients=recipients,
            html=html_body,
            sender=current_app.config['MAIL_DEFAULT_SENDER']
        )
        mail.send(msg)
        return True
    except Exception as e:
        current_app.logger.error(f"Error sending email: {e}")
        return False

def send_contact_confirmation(email, name):
    """Send confirmation email for contact form submission"""
    subject = "Thank you for contacting SplashWave Water Park"
    html_body = render_template('emails/contact_confirmation.html', name=name)
    return send_email(subject, [email], html_body)

def send_booking_confirmation(email, booking_ref):
    """Send booking confirmation email"""
    subject = f"Your SplashWave Booking Confirmation - {booking_ref}"
    html_body = render_template('emails/booking_confirmation.html', 
                              booking_ref=booking_ref)
    return send_email(subject, [email], html_body)

def send_welcome_email(email):
    """Send welcome email to newsletter subscribers"""
    subject = "Welcome to SplashWave Water Park Newsletter"
    html_body = render_template('emails/welcome.html')
    return send_email(subject, [email], html_body)