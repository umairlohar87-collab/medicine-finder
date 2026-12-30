# Medicine Availability Finder

A Flask + MySQL web application for searching medicines, comparing availability and prices across pharmacies, viewing generic/therapeutic alternatives, and managing pharmacy inventory and expiry alerts through an admin dashboard.

## Features

### Customer
- **Medicine Search**: Search active medicines by brand name, generic name, or medicine name.
- **Pharmacy Comparison**: Compare stock availability, pricing, pack size, shelf location, expiry date, and pharmacy details across pharmacies.
- **Generic & Therapeutic Alternatives**: View linked alternatives with approval/verification notes and a safety disclaimer.
- **Light/Dark Theme**: Built-in theme switcher with animated UI components.

### Authentication & Authorization
- Customer registration, login, and logout backed by Flask-Login, Flask-WTF (CSRF protection), and Werkzeug password hashing.
- Role-based access control (`customer` and `admin`) protecting all `/admin/*` routes.

### Admin Dashboard
- **Overview Dashboard**: Live catalog counts, low/out-of-stock alerts, and expiry alerts.
- **Medicine Catalog Management**: Add, edit, and activate/deactivate (soft-delete) medicines.
- **Pharmacy Management**: Add and update pharmacy branches (address, area, phone, opening hours, license number, distance).
- **Inventory Management**: Filter inventory by stock status or pharmacy and update price, quantity, expiry date, and batch number.
- **Expiry Alerts**: Monitor expired and near-expiry inventory sorted by earliest expiry date.

### JSON Support
Routes also return JSON responses when requested with an appropriate `Accept: application/json` header.

## Tech Stack

- **Backend**: Python, Flask 3.1, Flask-Login, Flask-WTF, WTForms, python-dotenv
- **Database**: MySQL 8.0, PyMySQL (raw SQL DAL with InnoDB schema)
- **Frontend**: Jinja2 templates, HTML, CSS, JavaScript
- **Testing**: pytest, pytest-flask
- **Containerization**: Docker Compose (MySQL 8.0)

## Project Structure

```text
medicine-finder/
├── app/
│   ├── __init__.py          # Flask app factory, extensions, error handlers
│   ├── config.py            # Config & TestingConfig loaded from .env
│   ├── db.py                # MySQL connection handling
│   ├── routes/
│   │   ├── __init__.py      # Blueprint registration
│   │   ├── _helpers.py      # Shared payload/JSON helpers
│   │   ├── auth_routes.py   # /register, /login, /logout
│   │   ├── customer_routes.py # /, /search, /medicine/<id>
│   │   └── admin_routes.py  # /admin/* protected routes
│   ├── services/
│   │   └── services.py      # Business logic and SQL queries
│   ├── static/
│   │   ├── css/style.css
│   │   └── js/main.js
│   └── templates/           # Jinja2 templates (auth, medicine, admin, errors)
├── tests/
│   ├── conftest.py
│   ├── test_backend.py
│   └── test_frontend.py
├── app.py                   # Entry point (Flask app instance)
├── run.py                   # Local development entry point
├── schema.sql               # Normalized MySQL 8.0+ database schema
├── seed.py                  # Database seeding script (supports --reset)
├── docker-compose.yml       # MySQL 8.0 service definition
├── requirements.txt         # Python dependencies
└── .env.example             # Example environment variables
```

## Database Schema

`schema.sql` creates the `medicine_finder` database with 5 InnoDB tables (`utf8mb4`):

- `USER` — accounts, password hashes, and roles (`customer`, `admin`)
- `MEDICINE` — brand/generic names, strength, dosage form, category, manufacturer, prescription flag, `is_active`
- `PHARMACY` — branch name, address, area, phone, opening hours, license number, distance
- `INVENTORY` — medicine/pharmacy stock, batch number, pack size, shelf location, price, quantity, expiry date
- `ALTERNATIVE` — links between medicines and approved/verified alternatives

## Getting Started

### Prerequisites
- Python 3.10+
- MySQL 8.0+ (local installation or Docker Desktop)

### 1. Clone and set up a virtual environment

```bash
git clone <your-repo-url>
cd medicine-finder
python -m venv venv
```

Activate the virtual environment:

- **Windows (PowerShell)**:
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
- **macOS / Linux**:
  ```bash
  source venv/bin/activate
  ```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env` and update the values for your environment:

```powershell
Copy-Item .env.example .env
```

```env
FLASK_APP=app.py
FLASK_ENV=development
FLASK_DEBUG=1
SECRET_KEY=change-this-secret-key-in-production

MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DB=medicine_finder

LOW_STOCK_THRESHOLD=10
EXPIRY_SOON_DAYS=30
```

### 4. Start MySQL

Using Docker Compose (starts MySQL 8.0 with an empty root password and creates `medicine_finder`):

```bash
docker compose up -d
```

Or use your local MySQL 8.0 server and make sure the credentials in `.env` match.

### 5. Initialize schema and seed data

```bash
python seed.py
```

To truncate existing tables and re-seed from scratch:

```bash
python seed.py --reset
```

The seed script populates:
- **3 pharmacies**: RAO Medicose, RAO Shahzaib Medical (Metroville, Karachi), and RAO MEDICAL AND COSMETIC (SITE AREA KARACHI)
- **140 distinct medicines** and **146 inventory records**
- Auto-linked generic/therapeutic alternatives
- **1 admin account** and **1 customer account**

### 6. Run the application

```bash
python app.py
```

(Alternatively, `python run.py` or `flask run`.)

Open `http://127.0.0.1:5000` in your browser.

## Demo Accounts

Seeded by `seed.py`:

| Role     | Email            | Password   |
| -------- | ---------------- | ---------- |
| Admin    | `admin@test.com` | `admin123` |
| Customer | `user@test.com`  | `user123`  |

## Key Routes

| Method(s)  | Route                              | Access   | Description                                      |
| ---------- | ---------------------------------- | -------- | ------------------------------------------------ |
| `GET`      | `/`                                | Public   | Home page with search bar and catalog stats      |
| `GET`      | `/search?q=<query>`                | Public   | Search active medicines                          |
| `GET`      | `/medicine/<id>`                   | Public   | Medicine details, pharmacy comparison, alternatives |
| `GET/POST` | `/register` (`/auth/register`)     | Public   | Register a new customer account                  |
| `GET/POST` | `/login` (`/auth/login`)           | Public   | Sign in                                          |
| `GET`      | `/logout` (`/auth/logout`)         | Auth     | Sign out                                         |
| `GET`      | `/admin/dashboard`                 | Admin    | Stats, low-stock alerts, and expiry alerts       |
| `GET/POST` | `/admin/medicines`                 | Admin    | List or add medicines                            |
| `POST`     | `/admin/medicines/<id>/edit`       | Admin    | Update or activate/deactivate a medicine         |
| `GET/POST` | `/admin/pharmacies`                | Admin    | List or add pharmacies                           |
| `POST`     | `/admin/pharmacies/<id>/edit`      | Admin    | Update a pharmacy                                |
| `GET/POST` | `/admin/inventory`                 | Admin    | View/filter inventory or submit updates          |
| `POST`     | `/admin/inventory/update`          | Admin    | Update price, quantity, expiry date, or batch no |
| `GET`      | `/admin/expiry` (`/admin/expiry-alerts`) | Admin | View expired and near-expiry items          |

## Running Tests

Make sure MySQL is running and seeded, then run:

```bash
pytest
```
