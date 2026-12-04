"""
Analytics routes for Flask.

This module handles analytics pages and JSON endpoints for charts.
"""
from flask import render_template, jsonify, request
from flask_login import login_required, current_user
from app.analytics import analytics_bp
from app.models import Transaction, Category, Budget
from app import db
from sqlalchemy import func, extract
from datetime import date, timezone, timedelta
import datetime
import calendar


def get_today_kolkata():
    """Get today's date in Asia/Kolkata timezone (UTC+5:30)."""
    tz = timezone(timedelta(hours=5, minutes=30))
    now = datetime.datetime.now(tz)
    return now.date()


def get_month_bounds(year, month):
    """Get first and last day of a month."""
    first_day = date(year, month, 1)
    last_day_num = calendar.monthrange(year, month)[1]
    last_day = date(year, month, last_day_num)
    return first_day, last_day


def get_last_6_months():
    """Get list of (year, month) tuples for last 6 months including current."""
    today = get_today_kolkata()
    months = []
    for i in range(5, -1, -1):
        year = today.year
        month = today.month - i
        while month <= 0:
            month += 12
            year -= 1
        months.append((year, month))
    return months


def get_transactions_for_month(user_id, year, month, trans_type=None):
    """Get transactions for a specific month."""
    first_day, last_day = get_month_bounds(year, month)
    query = Transaction.query.filter(
        Transaction.user_id == user_id,
        Transaction.date >= first_day,
        Transaction.date <= last_day
    )
    if trans_type:
        query = query.filter_by(type=trans_type)
    return query.all()


@analytics_bp.route('/')
@login_required
def index():
    """
    Analytics page with month selector, summary cards, tables, and charts.
    """
    # Get selected month from query params or default to current month
    today = get_today_kolkata()
    selected_year = request.args.get('year', today.year, type=int)
    selected_month = request.args.get('month', today.month, type=int)

    # Validate month/year
    if selected_month < 1 or selected_month > 12:
        selected_month = today.month
    if selected_year < 2000 or selected_year > 2100:
        selected_year = today.year

    first_day, last_day = get_month_bounds(selected_year, selected_month)

    # Get transactions for selected month
    transactions = Transaction.query.filter(
        Transaction.user_id == current_user.id,
        Transaction.date >= first_day,
        Transaction.date <= last_day
    ).order_by(Transaction.date.desc()).all()

    # Calculate totals for selected month
    income_trans = [t for t in transactions if t.type == 'income']
    expense_trans = [t for t in transactions if t.type == 'expense']

    total_income = sum(float(t.amount) for t in income_trans)
    total_expense = sum(float(t.amount) for t in expense_trans)
    balance = total_income - total_expense

    # Top spending category for selected month
    top_category = None
    if expense_trans:
        category_totals = {}
        for t in expense_trans:
            cat_name = t.category.name if t.category else 'Unknown'
            category_totals[cat_name] = category_totals.get(cat_name, 0) + float(t.amount)
        if category_totals:
            top_category = max(category_totals.items(), key=lambda x: x[1])

    # Category table for selected month (expenses by category)
    category_data = []
    if expense_trans:
        category_totals = {}
        for t in expense_trans:
            cat_name = t.category.name if t.category else 'Unknown'
            category_totals[cat_name] = category_totals.get(cat_name, {'count': 0, 'amount': 0})
            category_totals[cat_name]['count'] += 1
            category_totals[cat_name]['amount'] += float(t.amount)

        for cat_name, data in sorted(category_totals.items(), key=lambda x: x[1]['amount'], reverse=True):
            percentage = (data['amount'] / total_expense * 100) if total_expense > 0 else 0
            category_data.append({
                'name': cat_name,
                'count': data['count'],
                'amount': data['amount'],
                'percentage': percentage
            })

    # 6-month table data
    six_months = get_last_6_months()
    six_month_data = []
    for year, month in six_months:
        month_trans = get_transactions_for_month(current_user.id, year, month)
        month_income = sum(float(t.amount) for t in month_trans if t.type == 'income')
        month_expense = sum(float(t.amount) for t in month_trans if t.type == 'expense')
        month_balance = month_income - month_expense
        six_month_data.append({
            'year': year,
            'month': month,
            'month_name': date(year, month, 1).strftime('%B %Y'),
            'income': month_income,
            'expense': month_expense,
            'balance': month_balance,
            'has_data': len(month_trans) > 0
        })

    # Check if selected month has data
    has_data = len(transactions) > 0

    return render_template(
        'analytics/index.html',
        selected_year=selected_year,
        selected_month=selected_month,
        selected_month_name=first_day.strftime('%B %Y'),
        total_income=total_income,
        total_expense=total_expense,
        balance=balance,
        top_category=top_category,
        category_data=category_data,
        six_month_data=six_month_data,
        has_data=has_data,
        date=date
    )


@analytics_bp.route('/api/category-pie')
@login_required
def api_category_pie():
    """
    JSON endpoint for expenses by category pie chart.

    Query params:
    - year: year (default current)
    - month: month (default current)

    Returns:
    {
        "labels": [...],
        "data": [...],
        "has_data": bool
    }
    """
    today = get_today_kolkata()
    year = request.args.get('year', today.year, type=int)
    month = request.args.get('month', today.month, type=int)

    if month < 1 or month > 12:
        month = today.month
    if year < 2000 or year > 2100:
        year = today.year

    first_day, last_day = get_month_bounds(year, month)

    # Get expense transactions for the month
    expense_trans = Transaction.query.filter(
        Transaction.user_id == current_user.id,
        Transaction.type == 'expense',
        Transaction.date >= first_day,
        Transaction.date <= last_day
    ).all()

    if not expense_trans:
        return jsonify({
            'labels': [],
            'data': [],
            'has_data': False
        })

    # Aggregate by category
    category_totals = {}
    for t in expense_trans:
        cat_name = t.category.name if t.category else 'Unknown'
        category_totals[cat_name] = category_totals.get(cat_name, 0) + float(t.amount)

    # Sort by amount descending
    sorted_cats = sorted(category_totals.items(), key=lambda x: x[1], reverse=True)

    labels = [cat for cat, _ in sorted_cats]
    data = [amt for _, amt in sorted_cats]

    return jsonify({
        'labels': labels,
        'data': data,
        'has_data': True
    })


@analytics_bp.route('/api/income-expense-bar')
@login_required
def api_income_expense_bar():
    """
    JSON endpoint for income vs expense bar chart (last 6 months).

    Returns:
    {
        "labels": [...],  # month names
        "income": [...],
        "expense": [...],
        "has_data": bool
    }
    """
    six_months = get_last_6_months()

    labels = []
    income_data = []
    expense_data = []
    has_any_data = False

    for year, month in six_months:
        month_trans = get_transactions_for_month(current_user.id, year, month)
        month_income = sum(float(t.amount) for t in month_trans if t.type == 'income')
        month_expense = sum(float(t.amount) for t in month_trans if t.type == 'expense')

        labels.append(date(year, month, 1).strftime('%b %Y'))
        income_data.append(month_income)
        expense_data.append(month_expense)

        if month_trans:
            has_any_data = True

    return jsonify({
        'labels': labels,
        'income': income_data,
        'expense': expense_data,
        'has_data': has_any_data
    })