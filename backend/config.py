import os
from datetime import timedelta
from dotenv import load_dotenv

# Load environmental variables from .env file if it exists
load_dotenv()
# Dynamically locate the .env in backend directory next to config.py
backend_dir = os.path.abspath(os.path.dirname(__file__))
backend_env = os.path.join(backend_dir, '.env')
if os.path.exists(backend_env):
    load_dotenv(backend_env, override=True)

class Config:
    """Base configuration."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev_secret_key_change_me_in_production')
    FLASK_ENV = os.environ.get('FLASK_ENV', 'development')
    DEBUG = os.environ.get('FLASK_DEBUG', '1') == '1'
    
    # JWT configuration
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'dev_jwt_secret_key_change_me_in_production')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        seconds=int(os.environ.get('JWT_ACCESS_TOKEN_EXPIRES', 86400))
    )
    
    # Database configuration - fallback to sqlite for dev if postgres uri isn't provided
    db_url = os.environ.get('DATABASE_URL')
    if db_url and db_url.startswith('postgres://'):
        # Fix for newer SQLAlchemy versions that require postgresql:// instead of postgres://
        db_url = db_url.replace('postgres://', 'postgresql://', 1)
    
    # If no URL is specified or it is explicitly empty, fallback to SQLite
    SQLALCHEMY_DATABASE_URI = db_url or 'sqlite:///leximind.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # CORS Configuration
    cors_origins = os.environ.get('CORS_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174')
    CORS_ORIGINS = [origin.strip() for origin in cors_origins.split(',') if origin.strip()]
    
    # Upload folder
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', os.path.join(os.path.abspath(os.path.dirname(__file__)), 'uploads'))
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB limit
    
    # API configuration
    API_PREFIX = '/api'
    
    # Qdrant configuration
    QDRANT_URL = os.environ.get('QDRANT_URL', None)
    QDRANT_HOST = os.environ.get('QDRANT_HOST', 'localhost')
    QDRANT_PORT = int(os.environ.get('QDRANT_PORT', 6333))
    QDRANT_API_KEY = os.environ.get('QDRANT_API_KEY', None)
    QDRANT_COLLECTION = os.environ.get('QDRANT_COLLECTION', 'leximind_chunks')
    OPENAI_MODEL = os.environ.get('OPENAI_MODEL', 'gpt-4o')
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', None)
    GEMINI_MODEL = os.environ.get('GEMINI_MODEL', 'gemini-1.5-flash')


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True


class TestingConfig(Config):
    """Testing configuration."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    DEBUG = True


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    # Ensure database URL is strictly Postgres in production
    @property
    def SQLALCHEMY_DATABASE_URI(self):
        url = os.environ.get('DATABASE_URL')
        if not url or not url.startswith(('postgres://', 'postgresql://')):
            raise ValueError("DATABASE_URL must be a PostgreSQL connection string in production.")
        return url.replace('postgres://', 'postgresql://', 1)


# Mapping configuration classes to environment names
config_by_name = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig
}

def get_config():
    env = os.environ.get('FLASK_ENV', 'development').lower()
    return config_by_name.get(env, DevelopmentConfig)
