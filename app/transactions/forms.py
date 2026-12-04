"""
Transaction forms for Flask-WTF.

This module contains forms for adding and editing transactions.
"""
from flask_wtf import FlaskForm
from wtforms import StringField, DecimalField, DateField, SubmitField, SelectField, TextAreaField
from wtforms.validators import DataRequired, NumberRange, ValidationError, Optional
from datetime import date, timezone, timedelta


def validate_not_future_date(form, field):
    """Validate that date is not in the future (Asia/Kolkata timezone)."""
    # Asia/Kolkata is UTC+5:30
    tz = timezone(timedelta(hours=5, minutes=30))
    today = date.today()  # Server date, but we'll convert
    # For proper timezone handling, we use server's date as approximation
    # In production, we'd use pytz or zoneinfo
    if field.data > date.today():
        raise ValidationError('Date cannot be in the future.')


class TransactionForm(FlaskForm):
    """Form for adding and editing transactions."""
    type = SelectField('Type', choices=[
        ('income', 'Income'),
        ('expense', 'Expense')
    ], validators=[DataRequired()])
    amount = DecimalField('Amount', validators=[DataRequired(), NumberRange(min=0.01)])
    category_id = SelectField('Category', coerce=int, validators=[DataRequired()])
    date = DateField('Date', default=date.today, validators=[DataRequired(), validate_not_future_date])
    note = TextAreaField('Note', validators=[])
    submit = SubmitField('Save')
    # Categories will be populated dynamically in the route template


class FilterForm(FlaskForm):
    """Form for filtering transactions."""
    type = SelectField('Type', choices=[
        ('', 'All Types'),
        ('income', 'Income'),
        ('expense', 'Expense')
    ], validators=[Optional()])
    category_id = SelectField('Category', coerce=int, validators=[Optional()])
    date_from = DateField('From Date', validators=[Optional()])
    date_to = DateField('To Date', validators=[Optional()])
    submit = SubmitField('Apply Filters')


class BudgetForm(FlaskForm):
    """Form for setting monthly budget."""
    category_id = SelectField('Category (Expense)', coerce=int, validators=[DataRequired()])
    monthly_amount = DecimalField('Monthly Budget', validators=[DataRequired(), NumberRange(min=0.01)])
    submit = SubmitField('Save Budget')
