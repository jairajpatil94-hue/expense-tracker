"""
Analytics blueprint for Flask.

This module initializes the analytics blueprint for spending analysis and charts.
"""
from flask import Blueprint

analytics_bp = Blueprint('analytics', __name__, url_prefix='/analytics')