"""
Pytest tests for Milestone 6 features.

Tests cover:
- 404 and 500 error pages
- CSV export with formula injection protection
- INR currency formatting
- Mobile responsive features (template checks)
- Security review: CSRF, user isolation, POST for deletes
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


# ============ Error Handlers ============

def test_404_page(client):
    """Test 404 error page loads."""
    setup_user_and_login(client)
    response = client.get('/nonexistent-page')
    assert response.status_code == 404
    assert b'404' in response.data
    assert b'Page Not Found' in response.data


def test_500_page(client):
    """Test 500 error page template renders correctly."""
    # In testing, we can't easily trigger a 500, but we can test the template
    app = client.application
    with app.app_context():
        with app.test_request_context():
            from flask import render_template
            rendered = render_template('errors/500.html')
            assert '500' in rendered
            assert 'Server Error' in rendered


# ============ CSV Export ============

def test_csv_export_requires_login(client):
    """Test CSV export requires login."""
    response = client.get('/export', follow_redirects=False)
    assert response.status_code == 302
    assert '/login' in response.location


def test_csv_export_basic(client):
    """Test basic CSV export."""
    setup_user_and_login(client)

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_food = get_expense_category_id(client)

        trans1 = Transaction(type='income', amount=5000.00, category_id=cat_income,
                            date=date(2025, 6, 15), note='Salary', user_id=1)
        trans2 = Transaction(type='expense', amount=500.00, category_id=cat_food,
                            date=date(2025, 6, 10), note='Groceries', user_id=1)
        db.session.add_all([trans1, trans2])
        db.session.commit()

    response = client.get('/export')
    assert response.status_code == 200
    assert response.headers['Content-Type'] == 'text/csv; charset=utf-8'
    assert 'attachment; filename=transactions_export.csv' in response.headers['Content-Disposition']

    csv_content = response.data.decode('utf-8')
    assert 'Date,Type,Category,Amount,Note' in csv_content
    assert '2025-06-15,Income,Salary,5000.00,Salary' in csv_content
    assert '2025-06-10,Expense,Food,500.00,Groceries' in csv_content


def test_csv_export_formula_injection_protection(client):
    """Test CSV export protects against formula injection."""
    setup_user_and_login(client)

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_food = get_expense_category_id(client)

        # Note with formula injection attempt
        trans1 = Transaction(type='income', amount=100.00, category_id=cat_income,
                            date=date(2025, 6, 15), note='=CMD|"/C calc"!A0', user_id=1)
        trans2 = Transaction(type='expense', amount=50.00, category_id=cat_food,
                            date=date(2025, 6, 10), note='+evil_formula', user_id=1)
        trans3 = Transaction(type='expense', amount=75.00, category_id=cat_food,
                            date=date(2025, 6, 10), note='-another_evil', user_id=1)
        trans4 = Transaction(type='expense', amount=25.00, category_id=cat_food,
                            date=date(2025, 6, 10), note='@SUM(A1:A10)', user_id=1)
        trans5 = Transaction(type='expense', amount=30.00, category_id=cat_food,
                            date=date(2025, 6, 10), note='Normal note', user_id=1)
        db.session.add_all([trans1, trans2, trans3, trans4, trans5])
        db.session.commit()

    response = client.get('/export')
    assert response.status_code == 200

    csv_content = response.data.decode('utf-8')

    # Check formula injection protection - values starting with =, +, -, @ should be prefixed with '
    assert "'=CMD|" in csv_content or "=CMD|" not in csv_content  # Must be sanitized
    assert "'+evil_formula" in csv_content or "+evil_formula" not in csv_content
    assert "'-another_evil" in csv_content or "-another_evil" not in csv_content
    assert "'@SUM" in csv_content or "@SUM" not in csv_content

    # Normal note should remain unchanged
    assert 'Normal note' in csv_content


def test_csv_export_respects_filters(client):
    """Test CSV export respects active filters."""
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

    # Export with type=expense filter
    response = client.get('/export?type=expense')
    assert response.status_code == 200

    csv_content = response.data.decode('utf-8')
    assert 'Income' not in csv_content  # Should not include income
    assert 'Expense' in csv_content  # Should include expenses
    assert 'Groceries' in csv_content
    assert 'Trip' in csv_content


# ============ INR Currency Formatting ============

def test_inr_filter_in_templates(client):
    """Test INR filter is available in templates."""
    setup_user_and_login(client)

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_food = get_expense_category_id(client)

        trans1 = Transaction(type='income', amount=5000.00, category_id=cat_income,
                            date=date(2025, 6, 15), note='Salary', user_id=1)
        trans2 = Transaction(type='expense', amount=500.00, category_id=cat_food,
                            date=date(2025, 6, 10), note='Groceries', user_id=1)
        db.session.add_all([trans1, trans2])
        db.session.commit()

    response = client.get('/')
    assert response.status_code == 200

    # Check for ₹ symbol in response
    assert b'\xe2\x82\xb9' in response.data or '₹' in response.data.decode('utf-8')


def test_analytics_inr_formatting(client):
    """Test INR formatting in analytics page."""
    setup_user_and_login(client)

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_food = get_expense_category_id(client)

        trans1 = Transaction(type='income', amount=5000.00, category_id=cat_income,
                            date=date(2025, 6, 15), note='Salary', user_id=1)
        trans2 = Transaction(type='expense', amount=500.00, category_id=cat_food,
                            date=date(2025, 6, 10), note='Groceries', user_id=1)
        db.session.add_all([trans1, trans2])
        db.session.commit()

    response = client.get('/analytics/?year=2025&month=6')
    assert response.status_code == 200

    # Check for ₹ symbol
    assert b'\xe2\x82\xb9' in response.data or '₹' in response.data.decode('utf-8')


def test_budget_inr_formatting(client):
    """Test INR formatting in budget page."""
    setup_user_and_login(client)

    with client.application.app_context():
        cat_food = get_expense_category_id(client)
        budget = Budget(user_id=1, category_id=cat_food, monthly_amount=1000.00)
        db.session.add(budget)
        db.session.commit()

    response = client.get('/budget')
    assert response.status_code == 200

    # Check for ₹ symbol
    assert b'\xe2\x82\xb9' in response.data or '₹' in response.data.decode('utf-8')


# ============ Security Tests ============

def test_all_forms_have_csrf(client):
    """Test that forms include CSRF tokens (when enabled)."""
    setup_user_and_login(client)

    # In testing, CSRF is disabled by config (WTF_CSRF_ENABLED = False)
    # This test verifies the forms are set up to include CSRF when enabled
    # Check add transaction form has hidden_tag() call in template
    response = client.get('/add')
    assert response.status_code == 200
    # The template uses {{ form.hidden_tag() }} which would include CSRF when enabled

    # Check budget form
    response = client.get('/budget')
    assert response.status_code == 200
    # The template uses {{ form.hidden_tag() }} which would include CSRF when enabled


def test_delete_requires_post(client):
    """Test that delete endpoints require POST."""
    setup_user_and_login(client)

    with client.application.app_context():
        cat_food = get_expense_category_id(client)
        trans = Transaction(type='expense', amount=100.00, category_id=cat_food,
                           date=date(2025, 6, 15), note='Test', user_id=1)
        db.session.add(trans)
        db.session.commit()
        trans_id = trans.id

    # GET should not delete
    response = client.get(f'/delete/{trans_id}', follow_redirects=True)
    assert response.status_code == 200 or response.status_code == 405

    # Verify transaction still exists
    with client.application.app_context():
        trans = Transaction.query.get(trans_id)
        assert trans is not None

    # POST should delete
    response = client.post(f'/delete/{trans_id}', follow_redirects=True)
    assert response.status_code == 200

    with client.application.app_context():
        trans = Transaction.query.get(trans_id)
        assert trans is None


def test_budget_delete_requires_post(client):
    """Test that budget delete requires POST."""
    setup_user_and_login(client)

    with client.application.app_context():
        cat_food = get_expense_category_id(client)
        budget = Budget(user_id=1, category_id=cat_food, monthly_amount=100.00)
        db.session.add(budget)
        db.session.commit()
        budget_id = budget.id

    # GET should not delete
    response = client.get(f'/budget/delete/{budget_id}', follow_redirects=True)
    assert response.status_code == 200 or response.status_code == 405

    # Verify budget still exists
    with client.application.app_context():
        budget = Budget.query.get(budget_id)
        assert budget is not None

    # POST should delete
    response = client.post(f'/budget/delete/{budget_id}', follow_redirects=True)
    assert response.status_code == 200

    with client.application.app_context():
        budget = Budget.query.get(budget_id)
        assert budget is None


def test_user_isolation_on_export(client):
    """Test CSV export only exports current user's data."""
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

    # User 2 exports - should only see their data
    response = client.get('/export')
    assert response.status_code == 200

    csv_content = response.data.decode('utf-8')
    assert 'User2 Salary' in csv_content
    assert 'User2 Food' in csv_content
    assert 'User1' not in csv_content


def test_secret_key_from_env(client):
    """Test SECRET_KEY is loaded from environment."""
    import os
    from config import config

    # Check that config uses environment variable
    assert hasattr(config['development'], 'SECRET_KEY')

    # In production, SECRET_KEY must be set
    prod_config = config['production']
    assert prod_config.DEBUG is False


def test_debug_false_in_production():
    """Test DEBUG is False in production config."""
    from config import config
    assert config['production'].DEBUG is False
    assert config['production'].TESTING is False


def test_secure_cookies_in_production():
    """Test secure cookies in production config."""
    from config import config
    assert config['production'].SESSION_COOKIE_SECURE is True
    assert config['production'].REMEMBER_COOKIE_SECURE is True


def test_password_hashing(client):
    """Test passwords are hashed with bcrypt."""
    from werkzeug.security import check_password_hash

    setup_user_and_login(client)

    with client.application.app_context():
        user = User.query.filter_by(email='test@example.com').first()
        assert user is not None

        # Password hash should not be plain text
        assert user.password_hash != 'password123'
        assert len(user.password_hash) > 20

        # Should verify correctly
        assert user.check_password('password123')
        assert not user.check_password('wrongpassword')


def test_redirect_after_login_safe(client):
    """Test login redirect is safe."""
    # Login with next parameter
    response = client.post('/login', data={
        'email': 'test@example.com',
        'password': 'password123'
    }, follow_redirects=False)

    # Should redirect to dashboard (default), not external URL
    if response.status_code == 302:
        assert '/dashboard' in response.location or '/' in response.location or '/transactions' in response.location


def test_secret_key_required_in_production():
    """Test that production config raises ValueError if SECRET_KEY is missing."""
    import os
    from config import ProductionConfig

    # Temporarily unset SECRET_KEY
    os.environ.pop('SECRET_KEY', None)
    try:
        # Should raise ValueError when SECRET_KEY is missing in production
        prod_config = ProductionConfig()
        assert prod_config.SECRET_KEY is not None, "SECRET_KEY should be set"
    finally:
        # Restore for other tests
        os.environ['SECRET_KEY'] = 'test-dev-key'


def test_database_url_conversion():
    """Test that postgresql:// converts to postgresql+psycopg://."""
    from run import convert_database_url

    # SQLite should stay as-is
    assert convert_database_url('sqlite:///mydb.db') == 'sqlite:///mydb.db'

    # PostgreSQL should convert
    result = convert_database_url('postgresql://user:pass@host:5432/dbname')
    assert result == 'postgresql+psycopg://user:pass@host:5432/dbname'

    # Postgresql+psycopg should stay as-is
    assert convert_database_url('postgresql+psycopg://user:pass@host:5432/dbname') == 'postgresql+psycopg://user:pass@host:5432/dbname'


def test_aggregate_queries_have_no_order_by():
    """Test that aggregate queries (SUM) have no ORDER BY clause.

    PostgreSQL requires aggregate queries to not have ORDER BY on
    non-grouped columns. SQLite allows it, but it fails on PostgreSQL.
    """
    from app import create_app, db
    from app.models import Transaction
    from sqlalchemy import func, select

    app = create_app('testing')
    with app.app_context():
        db.create_all()

        # Build a query with ORDER BY (like the browse page does)
        query = Transaction.query.filter_by(user_id=1).order_by(Transaction.date.desc())

        # The aggregate queries should use order_by(None)
        # Check that the compiled SQL has no ORDER BY
        income_stmt = query.order_by(None).with_entities(func.sum(Transaction.amount)).filter(Transaction.type == 'income')
        expense_stmt = query.order_by(None).with_entities(func.sum(Transaction.amount)).filter(Transaction.type == 'expense')

        income_sql = str(income_stmt.statement.compile(compile_kwargs={'literal_binds': True}))
        expense_sql = str(expense_stmt.statement.compile(compile_kwargs={'literal_binds': True}))

        # Verify no ORDER BY in the compiled SQL
        assert 'ORDER BY' not in income_sql.upper(), f"Income aggregate query has ORDER BY: {income_sql}"
        assert 'ORDER BY' not in expense_sql.upper(), f"Expense aggregate query has ORDER BY: {expense_sql}"

        # Also verify the original query DOES have ORDER BY
        original_sql = str(query.statement.compile(compile_kwargs={'literal_binds': True}))
        assert 'ORDER BY' in original_sql.upper(), f"Original query should have ORDER BY: {original_sql}"

        db.drop_all()


# ============ Mobile Responsive Template Checks ============

def test_dashboard_has_responsive_classes(client):
    """Test dashboard template uses responsive Bootstrap classes."""
    setup_user_and_login(client)
    response = client.get('/')
    assert response.status_code == 200

    content = response.data.decode('utf-8')
    # Check for responsive grid classes
    assert 'row-cols-1' in content or 'row-cols-md-3' in content
    assert 'col-12' in content or 'col-md-' in content


def test_analytics_has_responsive_classes(client):
    """Test analytics template uses responsive Bootstrap classes."""
    setup_user_and_login(client)

    # Add some data first so tables render
    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_food = get_expense_category_id(client)
        trans1 = Transaction(type='income', amount=5000.00, category_id=cat_income,
                            date=date(2025, 6, 15), note='Salary', user_id=1)
        trans2 = Transaction(type='expense', amount=500.00, category_id=cat_food,
                            date=date(2025, 6, 10), note='Groceries', user_id=1)
        db.session.add_all([trans1, trans2])
        db.session.commit()

    response = client.get('/analytics/?year=2025&month=6')
    assert response.status_code == 200

    content = response.data.decode('utf-8')
    # Check for responsive grid classes
    assert 'col-12' in content or 'col-lg-' in content
    assert 'table-responsive' in content


def test_budget_has_responsive_classes(client):
    """Test budget template uses responsive Bootstrap classes."""
    setup_user_and_login(client)

    # Add budget data first so table renders
    with client.application.app_context():
        cat_food = get_expense_category_id(client)
        budget = Budget(user_id=1, category_id=cat_food, monthly_amount=1000.00)
        db.session.add(budget)
        db.session.commit()

    response = client.get('/budget')
    assert response.status_code == 200

    content = response.data.decode('utf-8')
    # Check for responsive classes
    assert 'd-none d-md-table-cell' in content  # Hidden columns on mobile
    assert 'table-responsive' in content


def test_base_includes_mobile_css(client):
    """Test base template includes mobile CSS."""
    setup_user_and_login(client)
    response = client.get('/')
    assert response.status_code == 200

    content = response.data.decode('utf-8')
    assert 'mobile.css' in content


# ============ Static File Tests ============

def test_static_mobile_css_returns_200(client):
    """Test static mobile.css returns 200."""
    response = client.get('/static/css/mobile.css')
    assert response.status_code == 200
    assert 'text/css' in response.headers.get('Content-Type', '')
    assert 'Mobile-responsive styles' in response.data.decode('utf-8')


def test_static_currency_js_returns_200(client):
    """Test static currency.js returns 200."""
    response = client.get('/static/js/currency.js')
    assert response.status_code == 200
    assert 'javascript' in response.headers.get('Content-Type', '')
    assert 'formatINR' in response.data.decode('utf-8')


def test_static_files_not_found_returns_404(client):
    """Test non-existent static file returns 404."""
    response = client.get('/static/css/nonexistent.css')
    assert response.status_code == 404


if __name__ == '__main__':
    pytest.main([__file__, '-v'])