"""
SQLAlchemy models for the Expense Tracker app.

This module defines all database models used in the application.
"""
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager
from flask_login import UserMixin


class User(UserMixin, db.Model):
    """User model for authentication."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    transactions = db.relationship('Transaction', backref='user', lazy=True, cascade='all, delete-orphan')
    budgets = db.relationship('Budget', backref='user', lazy=True, cascade='all, delete-orphan')
    categories = db.relationship('Category', backref='user', lazy=True, cascade='all, delete-orphan')

    def set_password(self, password):
        """Hash and set password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Check if provided password matches hash."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.email}>'


class Category(db.Model):
    """Category model for income/expense categories."""
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    # user_id can be NULL for system categories (available to all users)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    # System categories (for all users) have None user_id
    # User-specific categories have user_id (defaults created during registration)
    name = db.Column(db.String(60), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # 'income' or 'expense'

    def __repr__(self):
        return f'<Category {self.name}>'


class Transaction(db.Model):
    """Transaction model for income and expense records."""
    __tablename__ = 'transactions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # Transaction details
    type = db.Column(db.String(20), nullable=False)  # 'income' or 'expense'
    amount = db.Column(db.Numeric(12, 2), nullable=False)  # Currency values
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    note = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship to category
    category = db.relationship('Category', backref='transactions', lazy=True)

    def __repr__(self):
        return f'<Transaction {self.type} ${self.amount}>'


class Budget(db.Model):
    """Budget model for tracking monthly spending limits."""
    __tablename__ = 'budgets'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False)

    # Monthly budget amount
    monthly_amount = db.Column(db.Numeric(12, 2), nullable=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # One budget per category per user
    __table_args__ = (db.UniqueConstraint('user_id', 'category_id', name='unique_user_category_budget'),)

    @property
    def category_name(self):
        """Get category name for display."""
        return Category.query.get(self.category_id).name if self.category_id else None

    def __repr__(self):
        return f'<Budget ${self.monthly_amount} for {self.category_name}>'


@login_manager.user_loader
def load_user(user_id):
    """Load user by ID for Flask-Login."""
    return User.query.get(int(user_id))
