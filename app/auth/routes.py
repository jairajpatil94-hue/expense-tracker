"""
Authentication routes for Flask.

This module handles user signup, login, and logout functionality.
"""
from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.auth import auth_bp
from app.auth.forms import LoginForm, RegistrationForm
from app.models import User
from app import db
from sqlalchemy.exc import IntegrityError


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """
    User login route.

    GET: Display login form
    POST: Process login attempt
    """
    if current_user.is_authenticated:
        return redirect(url_for('transactions.browse'))

    form = LoginForm()

    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()

        if user is None or not user.check_password(form.password.data):
            flash('Invalid email or password.', 'danger')
            return redirect(url_for('auth.login'))

        login_user(user, remember=form.remember_me.data)
        next_page = request.args.get('next')

        flash(f'Welcome back, {user.email}!', 'success')
        return redirect(next_page or url_for('transactions.browse'))

    return render_template('auth/login.html', form=form)


@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    """
    User registration route.

    GET: Display registration form
    POST: Process registration attempt
    """
    if current_user.is_authenticated:
        return redirect(url_for('transactions.browse'))

    form = RegistrationForm()

    if form.validate_on_submit():
        user = User(email=form.email.data)

        # Set password with hashing
        user.set_password(form.password.data)

        # Add user to database
        try:
            db.session.add(user)
            db.session.commit()
            flash('Account created! Please log in.', 'success')
            return redirect(url_for('auth.login'))
        except IntegrityError:
            db.session.rollback()
            flash('Email already registered.', 'danger')
            return render_template('auth/signup.html', form=form)

    return render_template('auth/signup.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    """
    User logout route.

    Logs out the current user and redirects to login page.
    """
    email = current_user.email
    logout_user()
    flash(f'Successfully logged out, {email}.', 'info')
    return redirect(url_for('auth.login'))
