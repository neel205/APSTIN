from flask import Blueprint, render_template, redirect, url_for, request, jsonify
from services.auth_service import get_current_user
from utils.helpers import is_valid_email

main_bp = Blueprint('main', __name__)


@main_bp.route('/', strict_slashes=False)
def index():
    return render_template('index.html')

@main_bp.route('/dashboard', strict_slashes=False)
def dashboard():
    return render_template('dashboard.html')

@main_bp.route('/history', strict_slashes=False)
def history():
    user = get_current_user()
    return render_template('history.html', user=user, is_authenticated=bool(user))


@main_bp.route('/about', strict_slashes=False)
def about():
    return render_template('about.html')

@main_bp.route('/docs', strict_slashes=False)
def docs():
    return render_template('docs.html')

@main_bp.route('/settings', strict_slashes=False)
def settings():
    return render_template('settings.html')

@main_bp.route('/faq', strict_slashes=False)
def faq():
    return render_template('faq.html')

@main_bp.route('/contact', methods=['GET', 'POST'], strict_slashes=False)
def contact():
    if request.method == 'POST':
        data = request.get_json(silent=True) or request.form or {}
        name = (data.get('name') or '').strip()
        email = (data.get('email') or '').strip()
        message = (data.get('message') or '').strip()

        from services.contact_service import save_contact_message
        user = get_current_user()
        user_id = user.get("id") if user else None

        try:
            record = save_contact_message(
                name=name,
                email=email,
                message=message,
                user_id=user_id
            )
            if record:
                if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({
                        "success": True,
                        "message": "Message sent successfully."
                    })
                return render_template('contact.html', success="Message sent successfully.")
            else:
                if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({"error": "Failed to send message. Please try again."}), 500
                return render_template('contact.html', error="Failed to send message. Please try again.", form_data=data), 500
        except ValueError as ve:
            if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({"error": str(ve)}), 400
            return render_template('contact.html', error=str(ve), form_data=data), 400
        except Exception as e:
            if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({"error": "Failed to send message. Please try again."}), 500
            return render_template('contact.html', error="Failed to send message. Please try again.", form_data=data), 500

    return render_template('contact.html')



@main_bp.route('/changelog', strict_slashes=False)
def changelog():
    return render_template('changelog.html')

@main_bp.route('/roadmap', strict_slashes=False)
def roadmap():
    return render_template('roadmap.html')

@main_bp.route('/under-development', strict_slashes=False)
def under_development():
    return render_template('under_development.html')
