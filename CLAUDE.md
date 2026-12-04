# Personal Expense Tracker

## Project Overview

A web application for tracking personal income and expenses with categories, budgets, analytics, and CSV export. Built as an online project-based internship project using Flask, SQLAlchemy, and Bootstrap 5.

## Feature List

- ✅ User authentication (signup, login, logout)
- ✅ Add, edit, and delete income and expenses
- ✅ Category management
- ✅ Filter transactions by category, date range, and month
- ✅ Monthly budget vs actual spending comparison
- ✅ Monthly summary with totals
- ✅ Interactive charts for spending analysis
- ✅ CSV export functionality
- ✅ Mobile-friendly responsive UI

## Tech Stack

- **Backend**: Python 3.11+, Flask (app factory + blueprints)
- **Database**: SQLite (local), PostgreSQL (production)
- **ORM**: Flask-SQLAlchemy
- **Authentication**: Flask-Login
- **Forms**: Flask-WTF
- **Templates**: HTML5, Bootstrap 5
- **Charts**: Chart.js
- **Testing**: pytest
- **Security**: werkzeug.security password hashing (scrypt by default), CSRF protection, environment variables for secrets

## Project Structure

```
expense-tracker/
├── app/
│   ├── __init__.py              # App factory
│   ├── auth/                    # Authentication blueprint
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── forms.py
│   ├── transactions/            # Transactions blueprint
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── forms.py
│   ├── models.py                # SQLAlchemy models
│   └── templates/               # HTML templates
│       ├── base.html
│       ├── auth/
│       │   ├── login.html
│       │   ├── signup.html
│       │   └── logout.html
│       └── dashboard.html
├── config/                      # Configuration classes
├── tests/                       # pytest tests
├── static/                      # CSS, JS, images
├── multipart/                   # File uploads (uploads)
├── migrations/                  # Alembic migrations
├── .env                         # Environment variables (gitignored)
├── .env.example                 # Example env file
├── .gitignore                   # Git ignore patterns
├── CLAUDE.md                    # This file
├── requirements.txt             # Python dependencies
├── config.py                    # Runtime config
├── run.py                       # Application entry point
└── README.md                    # Project documentation
```

## Key Rules

1. **Password security**: Hash all passwords using werkzeug.security.generate_password_hash (scrypt by default)
2. **CSRF protection**: Use Flask-WTF CSRF tokens on all forms
3. **Data isolation**: Each user sees only their own transactions (user_id foreign key)
4. **Database types**: Store monetary values as `Numeric` in SQLAlchemy to avoid floating-point issues
5. **Secrets management**: Keep configuration secrets in environment variables, never hardcode
6. **Simplicity**: Keep code simple and well-commented for learning purposes
7. **Testing**: Use pytest for unit and integration tests

## Milestones

### 1. Project skeleton and home page ✅ DONE

**Status**: Complete

**Completed**:
- Project structure created
- Virtual environment set up
- Dependencies installed
- Application successfully launched
- Confirmed access in browser at `http://127.0.0.1:5000`

**Next**: Milestone 2 - Authentication (signup/login/logout)

See `run.py`, `config.py`, `requirements.txt`, and `app/__init__.py` for the completed skeleton.

---

### 2. Authentication

**Goal**: Implement user signup, login, and logout functionality with secure password handling.

**Tasks**:
- [ ] Create User model with email and hashed password
- [ ] Implement Flask-Login for session management
- [ ] Create signup form (email, password, confirmation)
- [ ] Create login form (email, password, "remember me")
- [ ] Implement registration route with password hashing
- [ ] Implement login route with authentication
- [ ] Implement logout route
- [ ] Protect routes with require_login decorator
- [ ] Add flash messages for user feedback
- [ ] Create HTML templates for auth pages
- [ ] Add tests for authentication flows

**Related files**:
- `app/auth/__init__.py`, `app/auth/routes.py`, `app/auth/forms.py`
- `app/models.py` (User model)
- `tests/test_auth.py`

---

### 3. Income and expense CRUD

**Goal**: Allow users to create, view, edit, and delete income and expense records.

**Tasks**:
- [ ] Create Transaction model with type (income/expense), amount, category, date, note
- [ ] Create Category model with name and optional parent category
- [ ] Create income/expense forms with fields
- [ ] Implement CRUD routes for income
- [ ] Implement CRUD routes for expenses
- [ ] Create listing/review page for transactions
- [ ] Create HTML templates for transaction management
- [ ] Add form validation and error handling
- [ ] Add tests for CRUD operations
- [ ] Add category routing to transaction forms

**Related files**:
- `app/transactions/__init__.py`, `app/transactions/routes.py`, `app/transactions/forms.py`
- `app/models.py` (Transaction, Category models)
- `tests/test_transactions.py`

---

### 4. Filters and budgets

**Goal**: Add filtering capabilities and monthly budget tracking.

**Tasks**:
- [ ] Add filters to transaction listing (category, date range, month)
- [ ] Create budget model with user_id, category, monthly_amount
- [ ] Add budget editing interface
- [ ] Create monthly budget vs actual comparison view
- [ ] Show visual budget progress (using Chart.js or Bootstrap progress)
- [ ] Update dashboard to show monthly summary
- [ ] Add tests for filtering and budget features
- [ ] Add category filtering to transaction forms

**Related files**:
- `app/transactions/routes.py` (filtering logic)
- `app/models.py` (Budget model)
- `app/templates/dashboard.html`
- `tests/test_filters.py`, `tests/test_budgets.py`

---

### 5. Analytics and charts

**Goal**: Visualize spending patterns and income/expense trends.

**Tasks**:
- [ ] Create spending by category chart using Chart.js
- [ ] Create income vs expense comparison chart
- [ ] Create monthly trend line chart
- [ ] Add date range filter for analytics
- [ ] Display key metrics (total income, total expense, balance)
- [ ] Make charts interactive with tooltips
- [ ] Add analytics page or section
- [ ] Optimize chart rendering performance
- [ ] Add tests for analytics calculations

**Related files**:
- `app/templates/dashboard.html` (chart container)
- `static/js/analytics.js` (Chart.js configuration)
- `tests/test_analytics.py`

---

### 6. Polish, CSV export, security review, README

**Goal**: Finalize the application with polish, export functionality, security review, and documentation.

**Tasks**:
- [ ] Style transactions table and forms with Bootstrap classes
- [ ] Add responsive design for mobile devices
- [ ] Implement CSV export for transactions
- [ ] Add confirmation prompts for destructive actions (delete)
- [ ] Run security review (CSRF, SQL injection, XSS, password security, secrets)
- [ ] Write comprehensive README with setup and deployment instructions
- [ ] Add comprehensive comments to all code
- [ ] Write unit tests for all major features
- [ ] Run full test suite and fix any failures
- [ ] Performance optimization if needed

**Related files**:
- `app/transactions/routes.py` (CSV export endpoint)
- `tests/test_security.py`
- `README.md`
- Security checklist addressed in tests and code

---

## Deployment Plan

**Platform**: Render (web hosting)
**Database**: Neon (PostgreSQL managed database)

**Deployment Steps** (after Milestone 6):
1. Set up Neon Postgres database and get connection URL
2. Set up Render web service
3. Configure environment variables in Render dashboard
4. Deploy code to Render
5. Configure redirect rules for secure HTTPS
6. Test deployment end-to-end

## Configuration

### Environment Variables

Create `.env` file (gitignored) with:
```
FLASK_APP=run.py
FLASK_ENV=development
SECRET_KEY=<your-secret-key>
DATABASE_URL=sqlite:///expense_tracker.db
```

For production (Neon), update `DATABASE_URL` to PostgreSQL connection string.

### Running the Application

```bash
# Activate venv
venv\Scripts\activate

# Run the app
run.py

# Run tests
pytest
```

### Database

The app starts with SQLite for easy development. At deployment time, switch to PostgreSQL via environment variable.

## Database Schema

### User (from auth)
- id: integer, primary key
- email: string (unique)
- password_hash: string
- created_at: timestamp

### Category
- id: integer, primary key
- user_id: integer (foreign key to User)
- name: string
- type: string (income/expense) - optional, for system defaults

### Transaction
- id: integer, primary key
- user_id: integer (foreign key to User)
- type: string (income/expense)
- amount: numeric
- category_id: integer (foreign key to Category)
- date: date
- note: text

### Budget
- id: integer, primary key
- user_id: integer (foreign key to User)
- category_id: integer (foreign key to Category)
- monthly_amount: numeric
- created_at: timestamp

## Learning Resources

- Flask official docs: https://flask.palletsprojects.com/
- SQLAlchemy docs: https://docs.sqlalchemy.org/
- Flask-Login docs: https://flask-login.readthedocs.io/
- Flask-WTF docs: https://flask-wtf.readthedocs.io/
- Bootstrap 5 docs: https://getbootstrap.com/
- Chart.js docs: https://www.chartjs.org/
