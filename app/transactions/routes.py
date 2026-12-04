"""
Transaction routes for Flask.

This module handles CRUD operations for income and expense records.
"""
from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.transactions import transactions_bp
from app.models import Transaction, Category
from app.transactions.forms import TransactionForm
from app import db
from datetime import date, timezone, timedelta


def get_categories_by_type(user_id, trans_type):
    """Get categories for user and system, filtered by type."""
    user_cats = Category.query.filter_by(user_id=user_id, type=trans_type).all()
    system_cats = Category.query.filter_by(user_id=None, type=trans_type).all()
    return user_cats + system_cats


def get_today_kolkata():
    """Get today's date in Asia/Kolkata timezone (UTC+5:30)."""
    tz = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(tz)
    return now.date()


from datetime import datetime


@transactions_bp.route('/')
@login_required
def browse():
    """
    Browse transactions page.

    Displays all transactions for the current user.
    """
    # Get all transactions for current user
    transactions = Transaction.query.filter_by(user_id=current_user.id).order_by(Transaction.date.desc()).all()

    # Get total income and expenses
    total_income = sum(t.amount for t in transactions if t.type == 'income')
    total_expense = sum(t.amount for t in transactions if t.type == 'expense')

    return render_template(
        'dashboard.html',
        transactions=transactions,
        total_income=total_income,
        total_expense=total_expense
    )


@transactions_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    """
    Add a new transaction.

    GET: Display transaction form
    POST: Process new transaction
    """
    form = TransactionForm()
    today_kolkata = get_today_kolkata()

    # Get categories based on selected type
    trans_type = form.type.data or 'expense'
    expense_cats = get_categories_by_type(current_user.id, 'expense')
    income_cats = get_categories_by_type(current_user.id, 'income')
    all_cats = expense_cats + income_cats

    form.category_id.choices = [(c.id, c.name) for c in all_cats]

    if form.validate_on_submit():
        # Validate category matches transaction type
        selected_cat = Category.query.get(form.category_id.data)
        if selected_cat and selected_cat.type != form.type.data:
            flash('Category type must match transaction type.', 'danger')
            return render_template('transactions/add.html', form=form, max_date=today_kolkata)

        # Validate date is not in future (Asia/Kolkata timezone)
        if form.date.data > today_kolkata:
            flash('Date cannot be in the future.', 'danger')
            return render_template('transactions/add.html', form=form, max_date=today_kolkata)

        # Create new transaction
        transaction = Transaction(
            type=form.type.data,
            amount=form.amount.data,
            category_id=form.category_id.data,
            date=form.date.data,
            note=form.note.data
        )

        current_user.transactions.append(transaction)
        db.session.commit()

        type_label = 'income' if transaction.type == 'income' else 'expense'
        flash(f'{type_label.capitalize()} added successfully!', 'success')
        return redirect(url_for('transactions.browse'))

    # Pass today's date in Kolkata timezone for max attribute
    return render_template('transactions/add.html', form=form, max_date=today_kolkata)


@transactions_bp.route('/edit/<int:transaction_id>', methods=['GET', 'POST'])
@login_required
def edit(transaction_id):
    """
    Edit an existing transaction.

    GET: Display edit form
    POST: Process update
    """
    transaction = Transaction.query.get_or_404(transaction_id)

    # Check ownership
    if transaction.user_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('transactions.browse'))

    form = TransactionForm(obj=transaction)

    # Get categories based on selected type
    trans_type = form.type.data or transaction.type
    expense_cats = get_categories_by_type(current_user.id, 'expense')
    income_cats = get_categories_by_type(current_user.id, 'income')
    all_cats = expense_cats + income_cats

    form.category_id.choices = [(c.id, c.name) for c in all_cats]

    if form.validate_on_submit():
        # Validate category matches transaction type
        selected_cat = Category.query.get(form.category_id.data)
        if selected_cat and selected_cat.type != form.type.data:
            flash('Category type must match transaction type.', 'danger')
            return render_template('transactions/edit.html', transaction=transaction, form=form)

        # Validate date is not in future (Asia/Kolkata timezone)
        today_kolkata = get_today_kolkata()
        if form.date.data > today_kolkata:
            flash('Date cannot be in the future.', 'danger')
            return render_template('transactions/edit.html', transaction=transaction, form=form)

        # Update transaction
        transaction.type = form.type.data
        transaction.amount = form.amount.data
        transaction.category_id = form.category_id.data
        transaction.date = form.date.data
        transaction.note = form.note.data

        db.session.commit()

        type_label = 'income' if transaction.type == 'income' else 'expense'
        flash(f'{type_label.capitalize()} updated successfully!', 'success')
        return redirect(url_for('transactions.browse'))

    return render_template('transactions/edit.html', transaction=transaction, form=form, max_date=get_today_kolkata())


@transactions_bp.route('/delete/<int:transaction_id>', methods=['POST'])
@login_required
def delete(transaction_id):
    """
    Delete a transaction.

    POST: Process deletion
    """
    transaction = Transaction.query.get_or_404(transaction_id)

    # Check ownership
    if transaction.user_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('transactions.browse'))

    type_label = 'income' if transaction.type == 'income' else 'expense'
    db.session.delete(transaction)
    db.session.commit()

    flash(f'{type_label.capitalize()} deleted.', 'info')
    return redirect(url_for('transactions.browse'))
