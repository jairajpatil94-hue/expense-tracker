"""
Flask Expense Tracker - Application Factory

This module sets up the Flask application using app factory pattern with blueprints.
"""
import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import config

# Initialize extensions
db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.session_protection = 'strong'


# Default system categories (user_id = None = available to all users)
DEFAULT_CATEGORIES = {
    'expense': ['Food', 'Travel', 'Bills', 'Entertainment', 'Shopping', 'Other Expense'],
    'income': ['Salary', 'Pocket Money', 'Freelance', 'Other Income']
}


def seed_system_categories():
    """Seed default system categories if they don't exist."""
    from app.models import Category
    # Check if system categories already exist (by name and type)
    existing = Category.query.filter_by(user_id=None).all()
    if existing:
        # Check if we need to rename old "Other" categories
        for cat in existing:
            if cat.name == 'Other' and cat.type == 'expense':
                cat.name = 'Other Expense'
            elif cat.name == 'Other' and cat.type == 'income':
                cat.name = 'Other Income'
        db.session.commit()
        return  # Already seeded

    for cat_type, names in DEFAULT_CATEGORIES.items():
        for name in names:
            cat = Category(name=name, type=cat_type, user_id=None)
            db.session.add(cat)
    db.session.commit()


def create_app(config_name=None):
    """
    Application factory.

    Args:
        config_name: Configuration name ('development', 'production', 'testing')

    Returns:
        Flask application instance
    """
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'development')

    app = Flask(__name__)

    # Load configuration
    app.config.from_object(config[config_name])

    # Initialize extensions with app
    db.init_app(app)
    login_manager.init_app(app)

    # Import models first (needed for blueprints)
    from app.models import User, Transaction, Category, Budget

    # Import routes to register them on blueprints
    from app.auth import routes as auth_routes
    from app.transactions import routes as trans_routes
    from app.analytics import routes as analytics_routes

    # Register blueprints
    from app.auth import auth_bp
    from app.transactions import transactions_bp
    from app.analytics import analytics_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(analytics_bp)

    # Create database tables and seed system categories
    with app.app_context():
        db.create_all()
        seed_system_categories()

    return app
