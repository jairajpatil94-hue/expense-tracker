"""
Flask Expense Tracker - Application Factory

This module sets up the Flask application using app factory pattern with blueprints.
"""
import os
from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import config

# Initialize extensions
db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.session_protection = 'strong'


# Jinja2 filters
def format_inr(amount):
    """Format a numeric amount as Indian Rupees (₹)."""
    if amount is None:
        return '₹0.00'
    try:
        return f'₹{float(amount):.2f}'
    except (ValueError, TypeError):
        return '₹0.00'


def format_inr_int(amount):
    """Format a numeric amount as Indian Rupees without decimals."""
    if amount is None:
        return '₹0'
    try:
        return f'₹{int(float(amount))}'
    except (ValueError, TypeError):
        return '₹0'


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

    # Register error handlers
    @app.errorhandler(404)
    def not_found_error(error):
        """Handle 404 Not Found errors."""
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 Internal Server Error errors."""
        db.session.rollback()
        return render_template('errors/500.html'), 500

    # Register custom Jinja2 filters
    app.jinja_env.filters['inr'] = format_inr
    app.jinja_env.filters['inr_int'] = format_inr_int

    return app
