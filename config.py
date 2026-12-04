"""
Configuration for Flask application.
Mixes environment variables with sensible defaults.
"""
import os
from dotenv import load_dotenv
from jinja2 import pass_context

# Load environment variables from .env file
load_dotenv()

class Config:
    """Base configuration."""
    # SECRET_KEY: use env var, with dev default that must be overridden in production
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    # Database URL - use SQLite by default for development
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
    # In production, SECRET_KEY and DATABASE_URL must be set
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True


class TestingConfig(Config):
    """Testing environment configuration."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'  # In-memory SQLite
    WTF_CSRF_ENABLED = False  # Disable CSRF for easier testing


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
