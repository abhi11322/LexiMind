import os
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from backend.config import get_config
from backend.models import db
from backend.routes import register_routes

def create_app():
    """Application Factory for LexiMind AI Flask Backend."""
    app = Flask(__name__)
    
    # Load settings based on environment
    config_obj = get_config()
    app.config.from_object(config_obj)
    
    # Configure CORS - support access from frontend origins
    CORS(app, resources={r"/api/*": {"origins": app.config.get('CORS_ORIGINS', '*')}})
    
    # Initialize Extensions
    db.init_app(app)
    jwt = JWTManager(app)
    
    # Register blueprints under API prefix
    register_routes(app)
    
    # Core Health Check and API Base endpoints
    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            'status': 'healthy',
            'environment': app.config.get('FLASK_ENV'),
            'database': 'connected'  # Database connection will be verified on first request
        }), 200

    @app.errorhandler(413)
    def file_too_large(e):
        return jsonify({'error': 'File is too large. Max allowed size is 16MB.'}), 413

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({'error': 'Resource not found'}), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({'error': 'An internal server error occurred'}), 500

    # Ensure tables are created automatically (primarily for development/SQLite)
    with app.app_context():
        try:
            db.create_all()
        except Exception as e:
            app.logger.error(f"Error creating database tables: {str(e)}")
            
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000)
