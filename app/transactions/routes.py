"""
Transaction routes for Flask.

This module handles CRUD operations for income and expense records.
"""
import csv
import io
from flask import render_template, redirect, url_for, flash, request, make_response
from flask_login import login_required, current_user
from app.transactions import transactions_bp
from app.models import Transaction, Category, Budget
from app.transactions.forms import TransactionForm, FilterForm, BudgetForm
from app import db
from datetime import date, timezone, timedelta
from sqlalchemy import func, extract
import datetime


def get_categories_by_type(user_id, trans_type):
    """Get categories for user and system, filtered by type."""
    user_cats = Category.query.filter_by(user_id=user_id, type=trans_type).all()
    system_cats = Category.query.filter_by(user_id=None, type=trans_type).all()
    return user_cats + system_cats


def get_today_kolkata():
    """Get today's date in Asia/Kolkata timezone (UTC+5:30)."""
    tz = timezone(timedelta(hours=5, minutes=30))
    now = datetime.datetime.now(tz)
    return now.date()


def build_filter_query(user_id, filter_form=None):
    """Build filtered transaction query based on form data."""
    query = Transaction.query.filter_by(user_id=user_id)

    if filter_form:
        if filter_form.type.data:
            query = query.filter_by(type=filter_form.type.data)
        if filter_form.category_id.data:
            query = query.filter_by(category_id=filter_form.category_id.data)
        if filter_form.date_from.data:
            query = query.filter(Transaction.date >= filter_form.date_from.data)
        if filter_form.date_to.data:
            query = query.filter(Transaction.date <= filter_form.date_to.data)

    return query


def build_filter_query_from_args(user_id, args):
    """Build filtered transaction query based on request.args."""
    query = Transaction.query.filter_by(user_id=user_id)

    if args.get('type') and args.get('type') != '':
        query = query.filter_by(type=args.get('type'))
    if args.get('category_id') and args.get('category_id', type=int) != 0:
        query = query.filter_by(category_id=args.get('category_id', type=int))
    if args.get('date_from'):
        query = query.filter(Transaction.date >= args.get('date_from'))
    if args.get('date_to'):
        query = query.filter(Transaction.date <= args.get('date_to'))

    return query


@transactions_bp.route('/')
@login_required
def browse():
    """
    Browse transactions page with filters and pagination.

    Displays filtered transactions for the current user.
    """
    # Use formdata=request.args to properly populate form from query string
    filter_form = FilterForm(formdata=request.args, meta={'csrf': False})

    # Populate category choices for filter form
    all_cats = get_categories_by_type(current_user.id, 'expense') + get_categories_by_type(current_user.id, 'income')
    filter_form.category_id.choices = [(0, 'All Categories')] + [(c.id, c.name) for c in all_cats]

    # Build filtered query using raw request.args to avoid form validation issues
    query = build_filter_query_from_args(current_user.id, request.args)
    query = query.order_by(Transaction.date.desc(), Transaction.id.desc())

    # Pagination
    page = request.args.get('page', 1, type=int)
    per_page = 20
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    transactions = pagination.items

    # Calculate totals for filtered results
    # Remove ordering for aggregate queries (PostgreSQL requires no ORDER BY on non-GROUP BY columns)
    total_income = query.order_by(None).with_entities(func.sum(Transaction.amount)).filter(Transaction.type == 'income').scalar() or 0
    total_expense = query.order_by(None).with_entities(func.sum(Transaction.amount)).filter(Transaction.type == 'expense').scalar() or 0

    # Budget warnings for current month
    today_kolkata = get_today_kolkata()
    current_year = today_kolkata.year
    current_month = today_kolkata.month

    # Get budgets for current user
    budgets = Budget.query.filter_by(user_id=current_user.id).all()
    budget_warnings = []

    for budget in budgets:
        # Get expenses for this category in current month
        month_expenses = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.user_id == current_user.id,
            Transaction.type == 'expense',
            Transaction.category_id == budget.category_id,
            extract('year', Transaction.date) == current_year,
            extract('month', Transaction.date) == current_month
        ).scalar() or 0

        if month_expenses > float(budget.monthly_amount):
            budget_warnings.append({
                'category': budget.category_name,
                'budget': float(budget.monthly_amount),
                'spent': float(month_expenses),
                'over': float(month_expenses) - float(budget.monthly_amount)
            })

    return render_template(
        'dashboard.html',
        transactions=transactions,
        pagination=pagination,
        filter_form=filter_form,
        total_income=total_income,
        total_expense=total_expense,
        budget_warnings=budget_warnings,
        current_month=today_kolkata.strftime('%B %Y')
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
            return render_template('transactions/edit.html', transaction=transaction, form=form, max_date=get_today_kolkata())

        # Validate date is not in future (Asia/Kolkata timezone)
        today_kolkata = get_today_kolkata()
        if form.date.data > today_kolkata:
            flash('Date cannot be in the future.', 'danger')
            return render_template('transactions/edit.html', transaction=transaction, form=form, max_date=today_kolkata)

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


@transactions_bp.route('/budget', methods=['GET', 'POST'])
@login_required
def budget():
    """
    Manage monthly budgets.

    GET: Display budget form and current budgets
    POST: Save/update budget
    """
    form = BudgetForm()

    # Get expense categories for budget (needed for both GET and POST validation)
    expense_cats = get_categories_by_type(current_user.id, 'expense')
    form.category_id.choices = [(c.id, c.name) for c in expense_cats]

    if form.validate_on_submit():
        # Check if budget exists for this category
        existing_budget = Budget.query.filter_by(
            user_id=current_user.id,
            category_id=form.category_id.data
        ).first()

        if existing_budget:
            existing_budget.monthly_amount = form.monthly_amount.data
            flash('Budget updated successfully!', 'success')
        else:
            new_budget = Budget(
                user_id=current_user.id,
                category_id=form.category_id.data,
                monthly_amount=form.monthly_amount.data
            )
            db.session.add(new_budget)
            flash('Budget created successfully!', 'success')

        db.session.commit()
        return redirect(url_for('transactions.budget'))

    # Get current budgets with spending for current month
    today_kolkata = get_today_kolkata()
    current_year = today_kolkata.year
    current_month = today_kolkata.month

    budgets = Budget.query.filter_by(user_id=current_user.id).all()
    budget_data = []

    for budget in budgets:
        month_expenses = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.user_id == current_user.id,
            Transaction.type == 'expense',
            Transaction.category_id == budget.category_id,
            extract('year', Transaction.date) == current_year,
            extract('month', Transaction.date) == current_month
        ).scalar() or 0

        spent = float(month_expenses)
        budget_amt = float(budget.monthly_amount)
        percent = (spent / budget_amt * 100) if budget_amt > 0 else 0

        budget_data.append({
            'id': budget.id,
            'category': budget.category_name,
            'budget': budget_amt,
            'spent': spent,
            'remaining': budget_amt - spent,
            'percent': percent,
            'over_budget': spent > budget_amt
        })

    return render_template(
        'transactions/budget.html',
        form=form,
        budget_data=budget_data,
        current_month=today_kolkata.strftime('%B %Y')
    )


@transactions_bp.route('/budget/delete/<int:budget_id>', methods=['POST'])
@login_required
def delete_budget(budget_id):
    """Delete a budget."""
    budget = Budget.query.get_or_404(budget_id)

    # Check ownership
    if budget.user_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('transactions.budget'))

    db.session.delete(budget)
    db.session.commit()

    flash('Budget deleted.', 'info')
    return redirect(url_for('transactions.budget'))


def sanitize_csv_value(value):
    """
    Sanitize a value for CSV export to prevent formula injection.

    Excel and other spreadsheet applications interpret values starting with
    =, +, -, @ as formulas. This function prepends a single quote to neutralize them.

    Args:
        value: The value to sanitize

    Returns:
        Sanitized string safe for CSV export
    """
    if value is None:
        return ''

    str_value = str(value)

    # Check for formula injection prefixes
    if str_value and str_value[0] in ('=', '+', '-', '@'):
        return "'" + str_value

    return str_value


@transactions_bp.route('/export')
@login_required
def export_csv():
    """
    Export transactions to CSV.

    Respects active filters from query parameters.
    Protects against spreadsheet formula injection.
    """
    # Build filtered query using raw request.args to match browse page
    query = build_filter_query_from_args(current_user.id, request.args)
    query = query.order_by(Transaction.date.desc(), Transaction.id.desc())

    transactions = query.all()

    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)

    # Write header
    writer.writerow(['Date', 'Type', 'Category', 'Amount', 'Note'])

    # Write data rows
    for trans in transactions:
        writer.writerow([
            sanitize_csv_value(trans.date.isoformat() if trans.date else ''),
            sanitize_csv_value(trans.type.capitalize()),
            sanitize_csv_value(trans.category.name if trans.category else 'N/A'),
            sanitize_csv_value(str(trans.amount)),
            sanitize_csv_value(trans.note or '')
        ])

    # Create response
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    response.headers['Content-Disposition'] = 'attachment; filename=transactions_export.csv'

    return response
