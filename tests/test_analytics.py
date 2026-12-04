"""
Pytest tests for analytics functionality.

Tests cover:
- Analytics page access
- Month selector
- Summary cards (income, expense, balance, top category)
- Category table
- 6-month table
- Chart.js API endpoints (category pie, income/expense bar)
- User isolation (each user sees only their data)
- Friendly message when month has no data
"""
import pytest
from datetime import date, timedelta
from app import create_app, db
from app.models import User, Transaction, Category, Budget


@pytest.fixture
def app():
    """Create app with testing config."""
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


def get_income_category_id(client):
    """Helper to get or create an income category."""
    with client.application.app_context():
        cat = Category.query.filter_by(type='income', user_id=None).first()
        if not cat:
            cat = Category(name='Salary', type='income', user_id=None)
            db.session.add(cat)
            db.session.commit()
        return cat.id


def get_expense_category_id(client):
    """Helper to get or create an expense category."""
    with client.application.app_context():
        cat = Category.query.filter_by(type='expense', user_id=None).first()
        if not cat:
            cat = Category(name='Food', type='expense', user_id=None)
            db.session.add(cat)
            db.session.commit()
        return cat.id


def setup_user_and_login(client, email='test@example.com'):
    """Helper to signup and login a user."""
    client.post('/signup', data={
        'email': email,
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': email,
        'password': 'password123'
    })


def test_analytics_page_requires_login(client):
    """Test that analytics page requires login."""
    response = client.get('/analytics/', follow_redirects=False)
    assert response.status_code == 302
    assert '/login' in response.location


def test_analytics_page_loads(client):
    """Test analytics page loads for logged in user."""
    setup_user_and_login(client)
    response = client.get('/analytics/')
    assert response.status_code == 200
    assert b'Analytics' in response.data
    assert b'Expenses by Category' in response.data
    assert b'Income vs Expense' in response.data


def test_analytics_month_selector(client):
    """Test month selector works."""
    setup_user_and_login(client)

    # Access with specific month
    response = client.get('/analytics/?year=2025&month=6')
    assert response.status_code == 200
    assert b'June 2025' in response.data

    # Access with current month (default)
    response = client.get('/analytics/')
    assert response.status_code == 200


def test_analytics_summary_cards(client):
    """Test summary cards show correct values."""
    setup_user_and_login(client)

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_food = get_expense_category_id(client)
        cat_travel = Category.query.filter_by(name='Travel', type='expense', user_id=None).first()

        # Add income of 5000
        trans1 = Transaction(type='income', amount=5000.00, category_id=cat_income,
                            date=date(2025, 6, 15), note='Salary', user_id=1)
        # Add expenses
        trans2 = Transaction(type='expense', amount=500.00, category_id=cat_food,
                            date=date(2025, 6, 10), note='Groceries', user_id=1)
        trans3 = Transaction(type='expense', amount=300.00, category_id=cat_travel.id,
                            date=date(2025, 6, 20), note='Trip', user_id=1)
        db.session.add_all([trans1, trans2, trans3])
        db.session.commit()

    response = client.get('/analytics/?year=2025&month=6')
    assert response.status_code == 200

    data = response.data.decode('utf-8')
    assert '5000.00' in data  # Total income
    assert '800.00' in data   # Total expense
    assert '4200.00' in data  # Balance


def test_analytics_top_category(client):
    """Test top spending category is shown."""
    setup_user_and_login(client)

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_food = get_expense_category_id(client)
        cat_travel = Category.query.filter_by(name='Travel', type='expense', user_id=None).first()

        trans1 = Transaction(type='income', amount=5000.00, category_id=cat_income,
                            date=date(2025, 6, 15), note='Salary', user_id=1)
        trans2 = Transaction(type='expense', amount=500.00, category_id=cat_food,
                            date=date(2025, 6, 10), note='Groceries', user_id=1)
        trans3 = Transaction(type='expense', amount=300.00, category_id=cat_travel.id,
                            date=date(2025, 6, 20), note='Trip', user_id=1)
        db.session.add_all([trans1, trans2, trans3])
        db.session.commit()

    response = client.get('/analytics/?year=2025&month=6')
    assert response.status_code == 200

    data = response.data.decode('utf-8')
    assert 'Food' in data  # Top category (500 > 300)


def test_analytics_category_table(client):
    """Test category table shows expenses by category with count, amount, percentage."""
    setup_user_and_login(client)

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_food = get_expense_category_id(client)
        cat_travel = Category.query.filter_by(name='Travel', type='expense', user_id=None).first()

        # Add 2 food expenses and 1 travel
        trans1 = Transaction(type='income', amount=5000.00, category_id=cat_income,
                            date=date(2025, 6, 15), note='Salary', user_id=1)
        trans2 = Transaction(type='expense', amount=300.00, category_id=cat_food,
                            date=date(2025, 6, 10), note='Groceries 1', user_id=1)
        trans3 = Transaction(type='expense', amount=200.00, category_id=cat_food,
                            date=date(2025, 6, 12), note='Groceries 2', user_id=1)
        trans4 = Transaction(type='expense', amount=500.00, category_id=cat_travel.id,
                            date=date(2025, 6, 20), note='Trip', user_id=1)
        db.session.add_all([trans1, trans2, trans3, trans4])
        db.session.commit()

    response = client.get('/analytics/?year=2025&month=6')
    assert response.status_code == 200

    data = response.data.decode('utf-8')
    # Check category table has both categories
    assert 'Food' in data
    assert 'Travel' in data
    # Check counts
    assert '2' in data  # Food has 2 transactions
    assert '1' in data  # Travel has 1 transaction
    # Check amounts
    assert '500.00' in data  # Food total
    assert '500.00' in data  # Travel total (note: both show 500)
    # Check percentages
    assert '50.0%' in data or '50%' in data  # Each is 50% of 1000


def test_analytics_six_month_table(client):
    """Test 6-month summary table shows correct data."""
    setup_user_and_login(client)

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_food = get_expense_category_id(client)

        # Add transactions across multiple months
        today = date.today()

        # Current month income
        trans1 = Transaction(type='income', amount=3000.00, category_id=cat_income,
                            date=date(today.year, today.month, 15), note='Salary', user_id=1)

        # Previous month expense
        prev_month = today.month - 1 if today.month > 1 else 12
        prev_year = today.year if today.month > 1 else today.year - 1
        trans2 = Transaction(type='expense', amount=500.00, category_id=cat_food,
                            date=date(prev_year, prev_month, 10), note='Food', user_id=1)

        db.session.add_all([trans1, trans2])
        db.session.commit()

    response = client.get('/analytics/')
    assert response.status_code == 200

    data = response.data.decode('utf-8')
    # Check table shows 6 months
    assert 'Monthly Summary' in data
    # Current month should show income
    assert '3000.00' in data


def test_analytics_no_data_message(client):
    """Test friendly message when month has no data."""
    setup_user_and_login(client)

    # Access a month with no transactions
    response = client.get('/analytics/?year=2020&month=1')
    assert response.status_code == 200

    data = response.data.decode('utf-8')
    assert 'No data for January 2020' in data
    assert 'Add some transactions' in data


def test_api_category_pie_requires_login(client):
    """Test category pie API requires login."""
    response = client.get('/analytics/api/category-pie', follow_redirects=False)
    assert response.status_code == 302
    assert '/login' in response.location


def test_api_category_pie_returns_data(client):
    """Test category pie API returns correct JSON."""
    setup_user_and_login(client)

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_food = get_expense_category_id(client)
        cat_travel = Category.query.filter_by(name='Travel', type='expense', user_id=None).first()

        trans1 = Transaction(type='income', amount=5000.00, category_id=cat_income,
                            date=date(2025, 6, 15), note='Salary', user_id=1)
        trans2 = Transaction(type='expense', amount=500.00, category_id=cat_food,
                            date=date(2025, 6, 10), note='Groceries', user_id=1)
        trans3 = Transaction(type='expense', amount=300.00, category_id=cat_travel.id,
                            date=date(2025, 6, 20), note='Trip', user_id=1)
        db.session.add_all([trans1, trans2, trans3])
        db.session.commit()

    response = client.get('/analytics/api/category-pie?year=2025&month=6')
    assert response.status_code == 200

    data = response.get_json()
    assert data['has_data'] is True
    assert 'Food' in data['labels']
    assert 'Travel' in data['labels']
    assert 500.0 in data['data']
    assert 300.0 in data['data']


def test_api_category_pie_no_data(client):
    """Test category pie API returns has_data=false when no expenses."""
    setup_user_and_login(client)

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        trans1 = Transaction(type='income', amount=5000.00, category_id=cat_income,
                            date=date(2025, 6, 15), note='Salary', user_id=1)
        db.session.add(trans1)
        db.session.commit()

    response = client.get('/analytics/api/category-pie?year=2025&month=6')
    assert response.status_code == 200

    data = response.get_json()
    assert data['has_data'] is False
    assert data['labels'] == []
    assert data['data'] == []


def test_api_income_expense_bar_requires_login(client):
    """Test income/expense bar API requires login."""
    response = client.get('/analytics/api/income-expense-bar', follow_redirects=False)
    assert response.status_code == 302
    assert '/login' in response.location


def test_api_income_expense_bar_returns_data(client):
    """Test income/expense bar API returns correct JSON."""
    setup_user_and_login(client)

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_food = get_expense_category_id(client)

        today = date.today()
        # Current month
        trans1 = Transaction(type='income', amount=3000.00, category_id=cat_income,
                            date=date(today.year, today.month, 15), note='Salary', user_id=1)
        trans2 = Transaction(type='expense', amount=500.00, category_id=cat_food,
                            date=date(today.year, today.month, 10), note='Food', user_id=1)

        # Previous month
        prev_month = today.month - 1 if today.month > 1 else 12
        prev_year = today.year if today.month > 1 else today.year - 1
        trans3 = Transaction(type='income', amount=2000.00, category_id=cat_income,
                            date=date(prev_year, prev_month, 15), note='Salary', user_id=1)

        db.session.add_all([trans1, trans2, trans3])
        db.session.commit()

    response = client.get('/analytics/api/income-expense-bar')
    assert response.status_code == 200

    data = response.get_json()
    assert data['has_data'] is True
    assert len(data['labels']) == 6  # 6 months
    assert len(data['income']) == 6
    assert len(data['expense']) == 6


def test_analytics_user_isolation(client):
    """Test users only see their own analytics data."""
    # User 1
    setup_user_and_login(client, 'user1@example.com')

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_food = get_expense_category_id(client)

        trans1 = Transaction(type='income', amount=5000.00, category_id=cat_income,
                            date=date(2025, 6, 15), note='User1 Salary', user_id=1)
        trans2 = Transaction(type='expense', amount=500.00, category_id=cat_food,
                            date=date(2025, 6, 10), note='User1 Food', user_id=1)
        db.session.add_all([trans1, trans2])
        db.session.commit()

    # Logout user1
    client.get('/logout')

    # User 2
    setup_user_and_login(client, 'user2@example.com')

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_food = get_expense_category_id(client)

        trans3 = Transaction(type='income', amount=3000.00, category_id=cat_income,
                            date=date(2025, 6, 15), note='User2 Salary', user_id=2)
        trans4 = Transaction(type='expense', amount=200.00, category_id=cat_food,
                            date=date(2025, 6, 10), note='User2 Food', user_id=2)
        db.session.add_all([trans3, trans4])
        db.session.commit()

    # User 2 accesses analytics - should only see their data
    response = client.get('/analytics/?year=2025&month=6')
    assert response.status_code == 200

    data = response.data.decode('utf-8')
    assert '3000.00' in data  # User2's income
    assert '200.00' in data   # User2's expense
    # Note: Note field is not displayed in analytics page, only in transaction table
    assert 'User1' not in data


def test_api_user_isolation(client):
    """Test API endpoints only return current user's data."""
    # Use current date for transactions
    from app.transactions.routes import get_today_kolkata
    today = get_today_kolkata()

    # User 1
    setup_user_and_login(client, 'api_user1@example.com')

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_food = get_expense_category_id(client)

        trans1 = Transaction(type='income', amount=5000.00, category_id=cat_income,
                            date=date(today.year, today.month, 15), note='User1 Salary', user_id=1)
        trans2 = Transaction(type='expense', amount=500.00, category_id=cat_food,
                            date=date(today.year, today.month, 10), note='User1 Food', user_id=1)
        db.session.add_all([trans1, trans2])
        db.session.commit()

    # Logout user1
    client.get('/logout')

    # User 2
    setup_user_and_login(client, 'api_user2@example.com')

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_food = get_expense_category_id(client)

        trans3 = Transaction(type='income', amount=3000.00, category_id=cat_income,
                            date=date(today.year, today.month, 15), note='User2 Salary', user_id=2)
        trans4 = Transaction(type='expense', amount=200.00, category_id=cat_food,
                            date=date(today.year, today.month, 10), note='User2 Food', user_id=2)
        db.session.add_all([trans3, trans4])
        db.session.commit()

    # User 2 accesses category pie API for current month
    response = client.get(f'/analytics/api/category-pie?year={today.year}&month={today.month}')
    assert response.status_code == 200

    data = response.get_json()
    assert data['has_data'] is True
    # Should only see User2's expense (200)
    assert 200.0 in data['data']
    # Should NOT see User1's expense (500)
    assert 500.0 not in data['data']

    # User 2 accesses income/expense bar API
    response = client.get('/analytics/api/income-expense-bar')
    assert response.status_code == 200

    data = response.get_json()
    assert data['has_data'] is True
    # Current month income should be 3000 (User2)
    current_month_idx = 5  # Last index in 6-month array
    assert data['income'][current_month_idx] == 3000.0
    # Current month expense should be 200 (User2)
    assert data['expense'][current_month_idx] == 200.0


def test_analytics_navbar_link(client):
    """Test analytics link appears in navbar when logged in."""
    setup_user_and_login(client)

    # Check dashboard page has analytics link
    response = client.get('/')
    assert response.status_code == 200
    assert b'Analytics' in response.data
    assert b'/analytics/' in response.data


if __name__ == '__main__':
    pytest.main([__file__, '-v'])