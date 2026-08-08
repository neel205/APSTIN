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
    
    # Register blueprints (Will be imported later)
    try:
        from routes.main_routes import main_bp
        from routes.api_routes import api_bp
        app.register_blueprint(main_bp)
        app.register_blueprint(api_bp, url_prefix='/api')
    except ImportError:
        pass
    
    # Ensure database tables are created
    with app.app_context():
        # Import models to ensure they are registered
        import models.history
        db.create_all()
        
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True)
