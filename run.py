#!/usr/bin/env python
"""
Flask Expense Tracker - Entry Point

This file sets up and runs the Flask application.
"""
import os
from app import create_app, db

# Get config from environment (default to development)
config_name = os.getenv("FLASK_ENV", "development")

# Create Flask app instance
app = create_app(config_name or "development")

if __name__ == "__main__":
    # Run the application
    app.run(host="127.0.0.1", port=5000, debug=False)
