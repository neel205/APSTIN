from flask import Blueprint, render_template

main_bp = Blueprint('main', __name__)

@main_bp.route('/', strict_slashes=False)
def index():
    return render_template('index.html')

@main_bp.route('/dashboard', strict_slashes=False)
def dashboard():
    return render_template('dashboard.html')

@main_bp.route('/history', strict_slashes=False)
def history():
    return render_template('history.html')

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

@main_bp.route('/contact', strict_slashes=False)
def contact():
    return render_template('contact.html')

@main_bp.route('/changelog', strict_slashes=False)
def changelog():
    return render_template('changelog.html')

@main_bp.route('/roadmap', strict_slashes=False)
def roadmap():
    return render_template('roadmap.html')
