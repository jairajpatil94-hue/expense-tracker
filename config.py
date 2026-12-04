"""
Configuration for Flask application.
Mixes environment variables with sensible defaults.
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


# Set default SECRET_KEY for local development if not already set
# This ensures Flask has a secret key for sessions, etc.
_flask_env = os.getenv('FLASK_ENV', 'development')
if _flask_env in ('development', 'default'):
    # Only set if not already set by .env file
    if os.getenv('SECRET_KEY') is None:
        os.environ['SECRET_KEY'] = 'dev-secret-key-change-in-production'


class Config:
    """Base configuration."""
    # SECRET_KEY read from environment
    SECRET_KEY = os.getenv('SECRET_KEY')
    # Database URL - use SQLite by default for development only
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///expense_tracker.db')
    # Use foreign keys
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Session configuration for Flask-Login
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = False  # Set to True in production
    PERMANENT_SESSION_LIFETIME = 2592000  # 30 days


class DevelopmentConfig(Config):
    """Development environment configuration."""
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    """Production environment configuration."""
    DEBUG = False
    TESTING = False
    # In production, SECRET_KEY and DATABASE_URL must be set via environment
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True


class TestingConfig(Config):
    """Testing environment configuration."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'  # In-memory SQLite
    WTF_CSRF_ENABLED = False  # Disable CSRF for easier testing


# Export config dictionary for app factory
# The app factory does: from config import config; app.config.from_object(config[config_name])
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}