"""
Transactions blueprint for Flask.

This module initializes the transactions blueprint for managing income/expense records.
"""
from flask import Blueprint

transactions_bp = Blueprint('transactions', __name__)
