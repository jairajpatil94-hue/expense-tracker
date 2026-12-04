#!/usr/bin/env python
"""
Flask Expense Tracker - Entry Point

This file sets up and runs the Flask application.
"""
import os
from urllib.parse import urlparse

from app import create_app, db


def convert_database_url(url):
    """
    Convert postgresql:// URL to postgresql+psycopg:// for SQLAlchemy 2.x compatibility.
    Keeps SQLite URLs as-is.
    """
    if url.startswith('postgresql://'):
        return url.replace('postgresql://', 'postgresql+psycopg://', 1)
    return url


def get_config_name():
    """Determine config name: production on Render, development otherwise."""
    # Check for Render production environment
    if os.getenv('RENDER') == 'true' or os.getenv('RENDER_EXTERNAL_SERVICE'):
        return 'production'
    return os.getenv('FLASK_ENV', 'development')


# Validate production environment variables before creating app
config_name = get_config_name()
raw_database_url = os.getenv('DATABASE_URL', 'sqlite:///expense_tracker.db')
database_url = convert_database_url(raw_database_url)

if config_name == 'production':
    if not os.getenv('SECRET_KEY'):
        raise ValueError(
            'SECRET_KEY environment variable is required in production. '
            'Set it via: export SECRET_KEY="your-secret-key"'
        )
    if not os.getenv('DATABASE_URL'):
        raise ValueError(
            'DATABASE_URL environment variable is required in production. '
            'Set it via: export DATABASE_URL="postgresql://user:pass@host:port/dbname"'
        )

# Override database URL in config if needed
os.environ['DATABASE_URL'] = database_url

# Create Flask app instance
app = create_app(config_name)

if __name__ == "__main__":
    # Run the application
    # Use gunicorn in production, app.run for local development
    port = int(os.environ.get('PORT', 5000))
    debug = config_name != 'production'
    app.run(host="0.0.0.0", port=port, debug=debug)