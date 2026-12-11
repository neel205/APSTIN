from flask import Flask
from config import Config
from database.db import db
import os

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize extensions
    db.init_app(app)
    
    # Ensure graph directory exists
    os.makedirs(app.config['GRAPH_DIR'], exist_ok=True)
    
    # Register blueprints
    try:
        from routes.main_routes import main_bp
        from routes.api_routes import api_bp
        from routes.auth_routes import auth_bp
        app.register_blueprint(main_bp)
        app.register_blueprint(api_bp, url_prefix='/api')
        app.register_blueprint(auth_bp)
    except ImportError as e:
        print(f"Error registering blueprints: {e}")

    # Custom Jinja Template Filters
    @app.template_filter('format_member_since')
    def format_member_since_filter(date_val):
        if not date_val:
            from datetime import datetime, timezone
            date_val = datetime.now(timezone.utc)
        if isinstance(date_val, str):
            try:
                from datetime import datetime
                clean_str = date_val.strip().replace("Z", "+00:00")
                dt = datetime.fromisoformat(clean_str)
            except Exception:
                try:
                    from datetime import datetime
                    dt = datetime.strptime(date_val[:10], "%Y-%m-%d")
                except Exception:
                    return str(date_val)
        else:
            dt = date_val

        try:
            return f"{dt.day} {dt.strftime('%B')} {dt.year}"
        except Exception:
            return str(date_val)

    # Inject auth context into all templates
    @app.context_processor
    def inject_user_context():
        from services.auth_service import get_current_user
        user = get_current_user()
        return {
            'current_user': user,
            'is_authenticated': bool(user),
            'supabase_url': app.config.get('SUPABASE_URL', ''),
            'supabase_anon_key': app.config.get('SUPABASE_ANON_KEY', '')
        }
    
    # Ensure database tables are created
    with app.app_context():
        import models.history
        db.create_all()
        try:
            from sqlalchemy import text
            with db.engine.connect() as conn:
                conn.execute(text("ALTER TABLE history ADD COLUMN user_id VARCHAR(100)"))
                conn.commit()
        except Exception:
            pass
        
    # Application Error Handlers
    @app.errorhandler(404)
    def page_not_found(e):
        from flask import render_template
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        from flask import render_template
        return render_template('500.html'), 500

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True)
