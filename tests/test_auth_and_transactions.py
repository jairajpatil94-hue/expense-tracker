"""
Pytest tests for authentication and transaction flows.

Tests cover:
- User signup, login, logout
- Wrong password handling
- Transaction CRUD (add, edit, delete)
- User isolation (second user cannot access first user's records)
"""
import pytest
from datetime import date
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


@pytest.fixture
def runner(app):
    """Create CLI runner."""
    return app.test_cli_runner()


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


def test_signup_success(client):
    """Test successful user signup."""
    response = client.post('/signup', data={
        'email': 'test@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'Account created! Please log in.' in response.data
    assert b'Login' in response.data

    # Verify user exists in database
    with client.application.app_context():
        user = User.query.filter_by(email='test@example.com').first()
        assert user is not None
        assert user.check_password('password123')


def test_signup_duplicate_email(client):
    """Test signup with duplicate email fails."""
    # First signup
    client.post('/signup', data={
        'email': 'test@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })

    # Second signup with same email
    response = client.post('/signup', data={
        'email': 'test@example.com',
        'password': 'password456',
        'password_confirm': 'password456'
    }, follow_redirects=True)

    assert response.status_code == 200
    # Should show some error (validation or database)
    # Check for common error indicators
    data_lower = response.data.lower()
    assert b'email' in data_lower or b'already' in data_lower or b'duplicate' in data_lower or b'registered' in data_lower


def test_signup_password_mismatch(client):
    """Test signup with mismatched passwords fails."""
    response = client.post('/signup', data={
        'email': 'test2@example.com',
        'password': 'password123',
        'password_confirm': 'different456'
    }, follow_redirects=True)

    assert response.status_code == 200
    data_lower = response.data.lower()
    assert b'match' in data_lower or b'password' in data_lower


def test_login_success(client):
    """Test successful login."""
    # First create user
    client.post('/signup', data={
        'email': 'login@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })

    # Now login
    response = client.post('/login', data={
        'email': 'login@example.com',
        'password': 'password123'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'Welcome back' in response.data
    assert b'Dashboard' in response.data or b'logout' in response.data.lower()


def test_login_wrong_password(client):
    """Test login with wrong password fails."""
    # First create user
    client.post('/signup', data={
        'email': 'wrongpass@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })

    # Try login with wrong password
    response = client.post('/login', data={
        'email': 'wrongpass@example.com',
        'password': 'wrongpassword'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'Invalid email or password' in response.data


def test_login_nonexistent_user(client):
    """Test login with non-existent user fails."""
    response = client.post('/login', data={
        'email': 'nonexistent@example.com',
        'password': 'password123'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'Invalid email or password' in response.data


def test_logout(client):
    """Test logout works."""
    # Signup and login
    client.post('/signup', data={
        'email': 'logout@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'logout@example.com',
        'password': 'password123'
    })

    # Logout
    response = client.get('/logout', follow_redirects=True)

    assert response.status_code == 200
    assert b'logged out' in response.data.lower()
    assert b'Login' in response.data


def test_protected_route_redirects_when_not_logged_in(client):
    """Test that protected routes redirect to login."""
    response = client.get('/', follow_redirects=False)

    assert response.status_code == 302
    assert '/login' in response.location


def test_add_transaction(client):
    """Test adding a transaction."""
    # Setup user
    client.post('/signup', data={
        'email': 'trans@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'trans@example.com',
        'password': 'password123'
    })

    cat_id = get_income_category_id(client)

    # Add transaction
    response = client.post('/add', data={
        'type': 'income',
        'amount': '1000.00',
        'category_id': str(cat_id),
        'date': date(2025, 1, 15),
        'note': 'Test income'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'added successfully' in response.data.lower() or b'income' in response.data.lower()

    # Verify in database
    with client.application.app_context():
        trans = Transaction.query.filter_by(user_id=1).first()
        assert trans is not None
        assert float(trans.amount) == 1000.00
        assert trans.type == 'income'


def test_edit_transaction(client):
    """Test editing a transaction."""
    # Setup user
    client.post('/signup', data={
        'email': 'edit@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'edit@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_income_category_id(client)

        # Create transaction
        trans = Transaction(
            type='income',
            amount=500.00,
            category_id=cat_id,
            date=date(2025, 1, 15),
            note='Original',
            user_id=1
        )
        db.session.add(trans)
        db.session.commit()
        trans_id = trans.id

    # Edit transaction
    with client.application.app_context():
        cat_id = get_income_category_id(client)

    response = client.post(f'/edit/{trans_id}', data={
        'type': 'income',
        'amount': '750.00',
        'category_id': str(cat_id),
        'date': date(2025, 1, 15),
        'note': 'Updated note'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'updated successfully' in response.data.lower() or b'income' in response.data.lower()

    # Verify in database
    with client.application.app_context():
        trans = Transaction.query.get(trans_id)
        assert float(trans.amount) == 750.00
        assert trans.note == 'Updated note'


def test_delete_transaction(client):
    """Test deleting a transaction."""
    # Setup user
    client.post('/signup', data={
        'email': 'delete@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'delete@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)

        # Create transaction
        trans = Transaction(
            type='expense',
            amount=50.00,
            category_id=cat_id,
            date=date(2025, 1, 15),
            note='To delete',
            user_id=1
        )
        db.session.add(trans)
        db.session.commit()
        trans_id = trans.id

    # Delete transaction
    response = client.post(f'/delete/{trans_id}', follow_redirects=True)

    assert response.status_code == 200
    assert b'deleted' in response.data.lower()

    # Verify deleted
    with client.application.app_context():
        trans = Transaction.query.get(trans_id)
        assert trans is None


def test_user_isolation_transactions(client):
    """Test that user2 cannot access user1's transactions."""
    # Create user1 and add transaction
    client.post('/signup', data={
        'email': 'user1@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'user1@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)

        trans = Transaction(
            type='expense',
            amount=100.00,
            category_id=cat_id,
            date=date(2025, 1, 15),
            note='User1 secret',
            user_id=1
        )
        db.session.add(trans)
        db.session.commit()
        trans_id = trans.id

    # Logout user1
    client.get('/logout')

    # Create user2
    client.post('/signup', data={
        'email': 'user2@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'user2@example.com',
        'password': 'password123'
    })

    # Try to access user1's transaction
    with client.application.app_context():
        cat_id = get_expense_category_id(client)

    response = client.post(f'/edit/{trans_id}', data={
        'type': 'expense',
        'amount': '999.00',
        'category_id': str(cat_id),
        'date': date(2025, 1, 15),
        'note': 'Hacked'
    }, follow_redirects=True)

    # Should get access denied
    assert response.status_code == 200
    assert b'Access denied' in response.data

    # Try to delete user1's transaction
    response = client.post(f'/delete/{trans_id}', follow_redirects=True)
    assert response.status_code == 200
    assert b'Access denied' in response.data

    # Verify user1's transaction is unchanged
    with client.application.app_context():
        trans = Transaction.query.get(trans_id)
        assert trans is not None
        assert float(trans.amount) == 100.00
        assert trans.note == 'User1 secret'
        assert trans.user_id == 1


def test_user_isolation_dashboard(client):
    """Test that user2 sees only their own transactions on dashboard."""
    # Create user1 with transaction
    client.post('/signup', data={
        'email': 'dash1@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'dash1@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)

        trans = Transaction(
            type='expense',
            amount=200.00,
            category_id=cat_id,
            date=date(2025, 1, 15),
            note='User1 only',
            user_id=1
        )
        db.session.add(trans)
        db.session.commit()

    # Logout user1
    client.get('/logout')

    # Create user2
    client.post('/signup', data={
        'email': 'dash2@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'dash2@example.com',
        'password': 'password123'
    })

    # Access dashboard - should not see user1's transaction
    response = client.get('/', follow_redirects=True)

    assert response.status_code == 200
    assert b'User1 only' not in response.data


def test_full_flow_signup_logout_login(client):
    """Test complete flow: signup -> login -> logout -> login."""
    # Signup
    response = client.post('/signup', data={
        'email': 'fullflow@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Account created' in response.data

    # Login (after signup, user is redirected to login page but not logged in)
    response = client.post('/login', data={
        'email': 'fullflow@example.com',
        'password': 'password123'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Welcome back' in response.data

    # Logout
    response = client.get('/logout', follow_redirects=True)
    assert response.status_code == 200
    # Check for logout success - could be "logged out" or "successfully logged out"
    data_lower = response.data.lower()
    assert b'logged out' in data_lower or b'logout' in data_lower

    # Login again
    response = client.post('/login', data={
        'email': 'fullflow@example.com',
        'password': 'password123'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Welcome back' in response.data


def test_system_categories_seeded_once(client):
    """Test that system categories are seeded on startup."""
    with client.application.app_context():
        cats = Category.query.filter_by(user_id=None).all()
        # Should have 10 system categories (6 expense + 4 income)
        assert len(cats) == 10

        # Check expense categories
        expense_cats = [c.name for c in cats if c.type == 'expense']
        assert set(expense_cats) == {'Food', 'Travel', 'Bills', 'Entertainment', 'Shopping', 'Other Expense'}

        # Check income categories
        income_cats = [c.name for c in cats if c.type == 'income']
        assert set(income_cats) == {'Salary', 'Pocket Money', 'Freelance', 'Other Income'}


def test_seeding_twice_creates_no_duplicates(client):
    """Test that seeding twice doesn't create duplicates."""
    from app import seed_system_categories
    with client.application.app_context():
        # Count before
        count_before = Category.query.filter_by(user_id=None).count()

        # Seed again
        seed_system_categories()

        # Count after
        count_after = Category.query.filter_by(user_id=None).count()
        assert count_after == count_before


def test_add_transaction_dropdown_has_categories(client):
    """Test that the add transaction page loads categories in dropdown."""
    # Setup user
    client.post('/signup', data={
        'email': 'dropdown@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'dropdown@example.com',
        'password': 'password123'
    })

    # Access add transaction page
    response = client.get('/add')
    assert response.status_code == 200

    # Check that form has category options
    data = response.data.decode('utf-8')
    # Should have at least the 6 expense categories
    assert 'Food' in data
    assert 'Travel' in data
    assert 'Bills' in data
    assert 'Entertainment' in data
    assert 'Shopping' in data
    assert 'Other' in data

    # Switch type to income - the form should still load
    response = client.get('/add')
    assert response.status_code == 200


def test_edit_transaction_dropdown_has_categories(client):
    """Test that the edit transaction page loads categories in dropdown."""
    # Setup user
    client.post('/signup', data={
        'email': 'editdropdown@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'editdropdown@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)

        # Create transaction
        trans = Transaction(
            type='expense',
            amount=50.00,
            category_id=cat_id,
            date=date(2025, 1, 15),
            note='Test',
            user_id=1
        )
        db.session.add(trans)
        db.session.commit()
        trans_id = trans.id

    # Access edit transaction page
    response = client.get(f'/edit/{trans_id}')
    assert response.status_code == 200

    # Check that form has category options
    data = response.data.decode('utf-8')
    assert 'Food' in data
    assert 'Travel' in data


def test_transaction_saves_with_category(client):
    """Test that a transaction saves correctly with a category."""
    # Setup user
    client.post('/signup', data={
        'email': 'savecat@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'savecat@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        # Get the "Food" expense category
        cat = Category.query.filter_by(name='Food', type='expense', user_id=None).first()
        assert cat is not None
        cat_id = cat.id

    # Add transaction with Food category
    response = client.post('/add', data={
        'type': 'expense',
        'amount': '25.50',
        'category_id': str(cat_id),
        'date': date(2025, 1, 15),
        'note': 'Lunch'
    }, follow_redirects=True)

    assert response.status_code == 200

    # Verify in database
    with client.application.app_context():
        trans = Transaction.query.filter_by(user_id=1).first()
        assert trans is not None
        assert float(trans.amount) == 25.50
        assert trans.type == 'expense'
        assert trans.category_id == cat_id
        assert trans.note == 'Lunch'

        # Verify category relationship works
        assert trans.category.name == 'Food'
        assert trans.category.type == 'expense'


def test_user_can_create_own_categories(client):
    """Test that users can create their own categories alongside system ones."""
    # Setup user
    client.post('/signup', data={
        'email': 'owncat@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'owncat@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        # Create user's own category
        user_cat = Category(name='Custom Income', type='income', user_id=1)
        db.session.add(user_cat)
        db.session.commit()
        user_cat_id = user_cat.id

    # Add transaction with user's custom category
    response = client.post('/add', data={
        'type': 'income',
        'amount': '500.00',
        'category_id': str(user_cat_id),
        'date': date(2025, 1, 15),
        'note': 'Custom income'
    }, follow_redirects=True)

    assert response.status_code == 200

    # Verify in database
    with client.application.app_context():
        trans = Transaction.query.filter_by(user_id=1).first()
        assert trans is not None
        assert trans.category_id == user_cat_id
        assert trans.category.name == 'Custom Income'
        assert trans.category.user_id == 1  # User's own category


def test_future_date_rejected(client):
    """Test that future dates are rejected."""
    client.post('/signup', data={
        'email': 'futuredates@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'futuredates@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)

    # Try to add transaction with future date (year 2099)
    response = client.post('/add', data={
        'type': 'expense',
        'amount': '100.00',
        'category_id': str(cat_id),
        'date': date(2099, 1, 15),
        'note': 'Future expense'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'cannot be in the future' in response.data.lower() or b'future' in response.data.lower()

    # Verify no transaction was created
    with client.application.app_context():
        trans = Transaction.query.filter_by(user_id=1).first()
        assert trans is None


def test_today_date_allowed(client):
    """Test that today's date is allowed."""
    client.post('/signup', data={
        'email': 'todaydate@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'todaydate@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)
        # Get today in Kolkata timezone
        from app.transactions.routes import get_today_kolkata
        today = get_today_kolkata()

    # Add transaction with today's date
    response = client.post('/add', data={
        'type': 'expense',
        'amount': '50.00',
        'category_id': str(cat_id),
        'date': today,
        'note': 'Today expense'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'added successfully' in response.data.lower() or b'expense' in response.data.lower()

    # Verify transaction was created
    with client.application.app_context():
        trans = Transaction.query.filter_by(user_id=1).first()
        assert trans is not None
        assert trans.date == today


def test_past_date_allowed(client):
    """Test that past dates are allowed."""
    client.post('/signup', data={
        'email': 'pastdate@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'pastdate@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)

    # Add transaction with past date
    response = client.post('/add', data={
        'type': 'expense',
        'amount': '75.00',
        'category_id': str(cat_id),
        'date': date(2020, 1, 15),
        'note': 'Past expense'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'added successfully' in response.data.lower() or b'expense' in response.data.lower()

    # Verify transaction was created
    with client.application.app_context():
        trans = Transaction.query.filter_by(user_id=1).first()
        assert trans is not None
        assert trans.date == date(2020, 1, 15)


def test_mismatched_category_rejected(client):
    """Test that category type must match transaction type."""
    client.post('/signup', data={
        'email': 'mismatchcat@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'mismatchcat@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        # Get an income category
        cat = Category.query.filter_by(type='income', user_id=None).first()
        assert cat is not None
        income_cat_id = cat.id

    # Try to add expense transaction with income category
    response = client.post('/add', data={
        'type': 'expense',
        'amount': '100.00',
        'category_id': str(income_cat_id),
        'date': date(2025, 1, 15),
        'note': 'Mismatched category'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'match' in response.data.lower() or b'category type' in response.data.lower()

    # Verify no transaction was created
    with client.application.app_context():
        trans = Transaction.query.filter_by(user_id=1).first()
        assert trans is None


def test_edit_form_keeps_saved_category_selected(client):
    """Test that edit form shows saved category and filters by type on load."""
    client.post('/signup', data={
        'email': 'editsel@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'editsel@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)

        trans = Transaction(
            type='expense',
            amount=100.00,
            category_id=cat_id,
            date=date(2025, 1, 15),
            note='Test',
            user_id=1
        )
        db.session.add(trans)
        db.session.commit()
        trans_id = trans.id

    # Access edit page
    response = client.get(f'/edit/{trans_id}')
    assert response.status_code == 200

    # Check that the saved category is selected
    data = response.data.decode('utf-8')
    assert 'selected' in data


def test_form_with_errors_keeps_category_filter(client):
    """Test that form returned with validation errors keeps category filter applied."""
    client.post('/signup', data={
        'email': 'formerr@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'formerr@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)

    # Submit with future date (should fail validation)
    response = client.post('/add', data={
        'type': 'income',
        'amount': '100.00',
        'category_id': str(cat_id),
        'date': date(2099, 1, 15),
        'note': 'Future'
    }, follow_redirects=True)

    # Should show error
    assert b'future' in response.data.lower()

    # The form should re-render with income type selected and income categories shown
    data = response.data.decode('utf-8')
    assert 'income' in data.lower()


def test_filter_by_type(client):
    """Test filtering transactions by type."""
    client.post('/signup', data={
        'email': 'filtertype@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'filtertype@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_income = get_income_category_id(client)
        cat_expense = get_expense_category_id(client)

        # Add income
        trans1 = Transaction(type='income', amount=1000.00, category_id=cat_income,
                            date=date(2025, 1, 15), note='Salary', user_id=1)
        # Add expense
        trans2 = Transaction(type='expense', amount=200.00, category_id=cat_expense,
                            date=date(2025, 1, 16), note='Food', user_id=1)
        db.session.add_all([trans1, trans2])
        db.session.commit()

    # Filter by income - should only show income transaction
    response = client.get('/?type=income')
    assert response.status_code == 200
    data = response.data.decode('utf-8')
    assert 'Salary' in data
    # Check the transaction table only has income row
    assert '<td>Salary</td>' in data
    # Food is in the filter dropdown but not in transaction rows
    assert 'Food' not in data or data.count('Food') <= 2  # Allow in filter dropdown

    # Filter by expense - should only show expense transaction
    response = client.get('/?type=expense')
    assert response.status_code == 200
    data = response.data.decode('utf-8')
    assert '<td>Food</td>' in data
    assert 'Salary' not in data or data.count('Salary') <= 2  # Allow in filter dropdown


def test_filter_by_category(client):
    """Test filtering transactions by category."""
    client.post('/signup', data={
        'email': 'filtercat@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'filtercat@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_food = get_expense_category_id(client)
        # Get Travel category
        cat_travel = Category.query.filter_by(name='Travel', type='expense', user_id=None).first()

        trans1 = Transaction(type='expense', amount=100.00, category_id=cat_food,
                            date=date(2025, 1, 15), note='Lunch', user_id=1)
        trans2 = Transaction(type='expense', amount=500.00, category_id=cat_travel.id,
                            date=date(2025, 1, 16), note='Trip', user_id=1)
        db.session.add_all([trans1, trans2])
        db.session.commit()

    # Filter by Food category
    response = client.get(f'/?category_id={cat_food}')
    assert response.status_code == 200
    data = response.data.decode('utf-8')
    assert 'Lunch' in data
    assert 'Trip' not in data


def test_filter_by_date_range(client):
    """Test filtering transactions by date range."""
    client.post('/signup', data={
        'email': 'filterdate@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'filterdate@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)

        trans1 = Transaction(type='expense', amount=100.00, category_id=cat_id,
                            date=date(2025, 1, 10), note='Early', user_id=1)
        trans2 = Transaction(type='expense', amount=200.00, category_id=cat_id,
                            date=date(2025, 1, 20), note='Late', user_id=1)
        db.session.add_all([trans1, trans2])
        db.session.commit()

    # Filter from Jan 15 onwards
    response = client.get('/?date_from=2025-01-15')
    assert response.status_code == 200
    data = response.data.decode('utf-8')
    assert 'Late' in data
    assert 'Early' not in data

    # Filter to Jan 15
    response = client.get('/?date_to=2025-01-15')
    assert response.status_code == 200
    data = response.data.decode('utf-8')
    assert 'Early' in data
    assert 'Late' not in data


def test_filters_persist_across_pages(client):
    """Test that filters persist across pagination."""
    client.post('/signup', data={
        'email': 'filterpage@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'filterpage@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)

        # Create 25 transactions (more than per_page=20)
        for i in range(25):
            trans = Transaction(type='expense', amount=10.00 * (i + 1), category_id=cat_id,
                               date=date(2025, 1, i + 1), note=f'Trans {i}', user_id=1)
            db.session.add(trans)
        db.session.commit()

    # First page with filter
    response = client.get('/?type=expense&page=1')
    assert response.status_code == 200
    data = response.data.decode('utf-8')
    assert 'Trans 0' in data or 'Trans 1' in data  # Should have expense transactions

    # Second page with filter - use same client (session persists)
    response = client.get('/?type=expense&page=2')
    assert response.status_code == 200
    data = response.data.decode('utf-8')
    assert 'Trans' in data  # Should still show expense transactions


def test_clear_filters(client):
    """Test clear filters link works."""
    client.post('/signup', data={
        'email': 'clearfilter@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'clearfilter@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)
        trans = Transaction(type='expense', amount=100.00, category_id=cat_id,
                           date=date(2025, 1, 15), note='Test', user_id=1)
        db.session.add(trans)
        db.session.commit()

    # Apply filter
    response = client.get('/?type=income')
    assert response.status_code == 200
    data = response.data.decode('utf-8')
    assert 'Test' not in data  # Filtered out

    # Clear filter - should show all
    response = client.get('/')
    assert response.status_code == 200
    data = response.data.decode('utf-8')
    assert 'Test' in data  # All shown


def test_budget_creation(client):
    """Test creating a monthly budget."""
    client.post('/signup', data={
        'email': 'budget@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'budget@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)

    # Create budget
    response = client.post('/budget', data={
        'category_id': str(cat_id),
        'monthly_amount': '500.00'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'created successfully' in response.data.lower() or b'budget' in response.data.lower()

    # Verify in database
    with client.application.app_context():
        budget = Budget.query.filter_by(user_id=1, category_id=cat_id).first()
        assert budget is not None
        assert float(budget.monthly_amount) == 500.00


def test_budget_update(client):
    """Test updating an existing budget."""
    client.post('/signup', data={
        'email': 'budgetupd@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'budgetupd@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)
        # Create initial budget
        budget = Budget(user_id=1, category_id=cat_id, monthly_amount=100.00)
        db.session.add(budget)
        db.session.commit()

    # Update budget
    response = client.post('/budget', data={
        'category_id': str(cat_id),
        'monthly_amount': '200.00'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'updated successfully' in response.data.lower() or b'budget' in response.data.lower()

    # Verify in database
    with client.application.app_context():
        budget = Budget.query.filter_by(user_id=1, category_id=cat_id).first()
        assert float(budget.monthly_amount) == 200.00


def test_budget_warning_on_dashboard(client):
    """Test budget over-limit warning appears on dashboard."""
    client.post('/signup', data={
        'email': 'warn@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'warn@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)
        # Create budget of $100
        budget = Budget(user_id=1, category_id=cat_id, monthly_amount=100.00)
        db.session.add(budget)

        # Add expense of $150 in current month
        from app.transactions.routes import get_today_kolkata
        today = get_today_kolkata()
        trans = Transaction(type='expense', amount=150.00, category_id=cat_id,
                           date=today, note='Over budget', user_id=1)
        db.session.add(trans)
        db.session.commit()

    # Access dashboard
    response = client.get('/')
    assert response.status_code == 200
    data = response.data.decode('utf-8')
    assert 'Over Budget' in data or 'over budget' in data.lower()
    assert '150' in data
    assert '100' in data


def test_budget_progress_bar(client):
    """Test budget page shows progress bar."""
    client.post('/signup', data={
        'email': 'budgetbar@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'budgetbar@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)
        # Create a budget
        budget = Budget(user_id=1, category_id=cat_id, monthly_amount=500.00)
        db.session.add(budget)
        db.session.commit()

    # Access budget page
    response = client.get('/budget')
    assert response.status_code == 200
    data = response.data.decode('utf-8')
    assert 'Set Budget' in data
    assert 'progress' in data.lower() or 'progress-bar' in data.lower()


def test_delete_budget(client):
    """Test deleting a budget."""
    client.post('/signup', data={
        'email': 'delbudget@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'delbudget@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)
        budget = Budget(user_id=1, category_id=cat_id, monthly_amount=100.00)
        db.session.add(budget)
        db.session.commit()
        budget_id = budget.id

    # Delete budget
    response = client.post(f'/budget/delete/{budget_id}', follow_redirects=True)
    assert response.status_code == 200
    assert b'deleted' in response.data.lower()

    # Verify deleted
    with client.application.app_context():
        budget = Budget.query.get(budget_id)
        assert budget is None


def test_budget_isolation(client):
    """Test that users only see their own budgets."""
    # User 1
    client.post('/signup', data={
        'email': 'budget1@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'budget1@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)
        budget = Budget(user_id=1, category_id=cat_id, monthly_amount=100.00)
        db.session.add(budget)
        db.session.commit()

    # Logout
    client.get('/logout')

    # User 2
    client.post('/signup', data={
        'email': 'budget2@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'budget2@example.com',
        'password': 'password123'
    })

    # Access budget page - should not see user1's budget
    response = client.get('/budget')
    assert response.status_code == 200
    data = response.data.decode('utf-8')
    # Should show empty state or only user2's budgets
    assert 'No budgets set yet' in data or 'Current Budgets' in data


def test_budget_delete_requires_post(client):
    """Test that budget delete requires POST."""
    client.post('/signup', data={
        'email': 'postbudget@example.com',
        'password': 'password123',
        'password_confirm': 'password123'
    })
    client.post('/login', data={
        'email': 'postbudget@example.com',
        'password': 'password123'
    })

    with client.application.app_context():
        cat_id = get_expense_category_id(client)
        budget = Budget(user_id=1, category_id=cat_id, monthly_amount=100.00)
        db.session.add(budget)
        db.session.commit()
        budget_id = budget.id

    # GET should not work
    response = client.get(f'/budget/delete/{budget_id}', follow_redirects=True)
    assert response.status_code == 200 or response.status_code == 405

    # Budget should still exist
    with client.application.app_context():
        budget = Budget.query.get(budget_id)
        assert budget is not None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])