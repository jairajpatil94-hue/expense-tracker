# Personal Expense Tracker

A web application for tracking personal income and expenses with categories, budgets, analytics, and CSV export. Built as an online project-based internship project using Flask, SQLAlchemy, and Bootstrap 5.

![Dashboard Screenshot](docs/screenshots/dashboard.png)
![Analytics Screenshot](docs/screenshots/analytics.png)
![Budget Screenshot](docs/screenshots/budget.png)
![Mobile View](docs/screenshots/mobile.png)

## Features

- **User Authentication**: Secure signup, login, and logout with werkzeug.security password hashing (scrypt by default)
- **Transaction Management**: Add, edit, and delete income and expense records
- **Category Management**: System categories (Food, Travel, Bills, etc.) and user-created categories
- **Filtering**: Filter transactions by type, category, and date range
- **Monthly Budgets**: Set spending limits per category with visual progress bars
- **Budget Alerts**: Dashboard warnings when spending exceeds budget
- **Analytics Dashboard**: Visual charts for spending analysis
  - Expenses by category (pie chart)
  - Income vs Expense comparison (bar chart)
  - Monthly trend summary (6-month table)
- **CSV Export**: Export filtered transactions with formula injection protection
- **Indian Rupees (₹)**: All amounts displayed in INR
- **Mobile Responsive**: Works great on phones, tablets, and desktop
- **Security**: CSRF protection, user data isolation, POST for deletes, secure cookies

## Tech Stack

- **Backend**: Python 3.11+, Flask (app factory + blueprints)
- **Database**: SQLite (development), PostgreSQL (production)
- **ORM**: Flask-SQLAlchemy
- **Authentication**: Flask-Login
- **Forms**: Flask-WTF with CSRF protection
- **Templates**: HTML5, Bootstrap 5
- **Charts**: Chart.js
- **Testing**: pytest (76 tests passing)
- **Security**: werkzeug.security password hashing (scrypt by default), CSRF protection, environment variables for secrets

## Project Structure

```
expense-tracker/
├── app/
│   ├── __init__.py              # App factory with error handlers & filters
│   ├── auth/                    # Authentication blueprint
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── forms.py
│   ├── transactions/            # Transactions blueprint
│   │   ├── __init__.py
│   │   ├── routes.py            # Includes CSV export
│   │   └── forms.py
│   ├── analytics/               # Analytics blueprint
│   │   ├── __init__.py
│   │   └── routes.py            # Chart API endpoints
│   ├── models.py                # SQLAlchemy models
│   └── templates/               # HTML templates
│       ├── base.html
│       ├── auth/
│       │   ├── login.html
│       │   └── signup.html
│       ├── transactions/
│       │   ├── add.html
│       │   ├── edit.html
│       │   └── budget.html
│       ├── analytics/
│       │   └── index.html
│       ├── dashboard.html
│       └── errors/
│           ├── 404.html
│           └── 500.html
├── config/                      # Configuration classes
├── tests/                       # pytest tests (76 tests)
├── static/                      # CSS, JS
│   ├── css/mobile.css
│   └── js/currency.js
├── .env.example                 # Example environment file
├── .gitignore
├── CLAUDE.md                    # Project instructions
├── requirements.txt             # Python dependencies
├── config.py                    # Runtime config
├── run.py                       # Application entry point
└── README.md                    # This file
```

## Quick Start

### Prerequisites

- Python 3.11+
- pip (Python package manager)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd expense-tracker
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   copy .env.example .env
   # Edit .env and set a strong SECRET_KEY
   ```

5. **Run the application**
   ```bash
   python run.py
   ```

6. **Open in browser**
   Navigate to `http://127.0.0.1:5000`

### Configuration

Create a `.env` file with the following variables:

```env
FLASK_APP=run.py
FLASK_ENV=development
SECRET_KEY=your-strong-secret-key-here
DATABASE_URL=sqlite:///expense_tracker.db
```

For production:
```env
FLASK_ENV=production
SECRET_KEY=your-very-long-random-secret-key
DATABASE_URL=postgresql://user:pass@host:port/dbname
SESSION_COOKIE_SECURE=True
REMEMBER_COOKIE_SECURE=True
```

## Running Tests

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_milestone6.py -v

# Run with coverage
pytest --cov=app tests/
```

Expected output: **76 tests passing**

## Usage

### Adding Transactions

1. Click "Add Transaction" on the dashboard
2. Select type (Income/Expense)
3. Enter amount, category, date, and optional note
4. Click "Save"

### Setting Budgets

1. Click "Manage Budgets" on the dashboard
2. Select a category and enter monthly amount
3. Click "Save Budget"
4. Progress bars show spending vs budget
5. Dashboard alerts when over budget

### Viewing Analytics

1. Click "Analytics" in navigation
2. Select month/year to analyze
3. View:
   - Summary cards (income, expenses, balance, top category)
   - Expenses by category pie chart
   - Income vs expense bar chart (6 months)
   - Category breakdown table
   - 6-month summary table

### Exporting Data

1. Apply filters on dashboard (optional)
2. Click "Export CSV"
3. CSV downloads with filtered transactions
4. Protected against spreadsheet formula injection

## Security Features

- **Password Hashing**: werkzeug.security.generate_password_hash (scrypt by default)
- **CSRF Protection**: Flask-WTF on all forms
- **User Isolation**: All queries filtered by user_id
- **Safe Deletes**: POST-only endpoints with confirmation
- **Secure Sessions**: HttpOnly, Secure cookies in production
- **Formula Injection Protection**: CSV export sanitizes `=`, `+`, `-`, `@` prefixes
- **XSS Prevention**: Jinja2 auto-escaping
- **Environment Secrets**: SECRET_KEY from environment variables

## Deployment

### Render + Neon (Recommended)

1. **Set up Neon PostgreSQL**
   - Create Neon project
   - Copy connection string

2. **Deploy to Render**
   - Connect GitHub repository
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn run:app`
   - Add environment variables in Render dashboard

3. **Configure Render**
   - `FLASK_ENV=production`
   - `SECRET_KEY=<generate-strong-key>`
   - `DATABASE_URL=<neon-connection-string>`
   - `SESSION_COOKIE_SECURE=True`
   - `REMEMBER_COOKIE_SECURE=True`

## Screenshots

| Dashboard | Analytics | Budget |
|-----------|-----------|--------|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Analytics](docs/screenshots/analytics.png) | ![Budget](docs/screenshots/budget.png) |

| Mobile Dashboard | Mobile Analytics |
|------------------|------------------|
| ![Mobile Dashboard](docs/screenshots/mobile-dashboard.png) | ![Mobile Analytics](docs/screenshots/mobile-analytics.png) |

## License

MIT License - see LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes and add tests
4. Run test suite: `pytest`
5. Submit pull request

---

Built as part of an online project-based internship.