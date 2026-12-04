"""
Authentication blueprint for Flask.

This module initializes the authentication blueprint for user login/signup/logout.
"""
from flask import Blueprint

auth_bp = Blueprint('auth', __name__)
