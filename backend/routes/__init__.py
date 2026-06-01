from backend.routes.auth import auth_bp
from backend.routes.documents import documents_bp
from backend.routes.chunks import chunks_bp
from backend.routes.analysis import analysis_bp
from backend.routes.chat import chat_bp
from backend.routes.comparisons import comparisons_bp
from backend.routes.search import search_bp

def register_routes(app):
    """Registers all API blueprints on the Flask app instance."""
    prefix = app.config.get('API_PREFIX', '/api')
    
    app.register_blueprint(auth_bp, url_prefix=f"{prefix}/auth")
    app.register_blueprint(documents_bp, url_prefix=f"{prefix}/documents")
    app.register_blueprint(chunks_bp, url_prefix=f"{prefix}/chunks")
    app.register_blueprint(analysis_bp, url_prefix=f"{prefix}/analysis")
    app.register_blueprint(chat_bp, url_prefix=f"{prefix}/chat")
    app.register_blueprint(comparisons_bp, url_prefix=f"{prefix}/comparisons")
    app.register_blueprint(search_bp, url_prefix=f"{prefix}/search")

