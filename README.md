# Heat Load Calculator

Flask-based cold-room and heat-load estimation application with user authentication, report history, printable reports, and admin user management.

## Current Features

- User login and signup
- Session-based multi-step heat-load workflow
- Customer, site, and heat-input forms
- Detailed calculation summary
- Printable professional report
- Save and reopen report history
- Edit previously saved reports
- Admin reference page
- Admin user management with create, edit, active, inactive, and remove flow
- PostgreSQL-backed users and calculation history

## Actual Project Structure

```text
Main Heatload/
|-- app.py
|-- requirements.txt
|-- README.md
|-- CODE_STRUCTURE_FLOW.md
|-- USER_MANAGEMENT_VERIFICATION.md
|-- heatload/
|   |-- __init__.py
|   |-- calculator.py
|   `-- database.py
|-- templates/
|   |-- base_app.html
|   |-- calculation.html
|   |-- customer_information.html
|   |-- heat_load_input.html
|   |-- history.html
|   |-- login.html
|   |-- profile.html
|   |-- reference.html
|   |-- report.html
|   |-- site_conditions.html
|   `-- user_management.html
`-- static/
    |-- css/
    |-- data/
    `-- img/
```

## Main Modules

### `app.py`

Main Flask entry point.

Handles:
- auth routes
- session management
- multi-step form navigation
- calculation/report routes
- history routes
- admin routes
- API routes

### `heatload/calculator.py`

Calculation engine.

Handles:
- transmission load
- infiltration load
- product cooling load
- internal electrical load
- safety factor
- total kW and TR

### `heatload/database.py`

PostgreSQL data layer.

Handles:
- database initialization
- user create/login lookup
- profile/user listing
- report save/update/load/history
- admin user delete

## End-to-End User Flow

1. User opens `/`
2. If not logged in, app redirects to `/login`
3. After successful login, user lands on `/history`
4. User starts a new calculation through:
   - `/customer`
   - `/site-conditions`
   - `/heat-load-input`
   - `/calculation`
   - `/report`
5. User can save the report with `/save-report`
6. Saved reports appear in `/history`
7. A saved report can be:
   - viewed with `/view_report/<calc_id>`
   - reopened for editing with `/edit_report/<calc_id>`

## Admin Flow

Admin-only pages:

- `/users`
- `/reference`

### User Management

Admin can:
- create user
- edit user details
- set status to `Active`
- set status to `Inactive`
- set status to `Remove`

`Remove` deletes:
- the user
- all saved calculations for that user

Safety rule:
- logged-in admin cannot deactivate or remove their own account

## Available Routes

### Auth

- `GET/POST /login`
- `POST /signup`
- `GET /logout`

### Main App

- `GET /`
- `GET /profile`
- `GET/POST /customer`
- `GET/POST /site-conditions`
- `GET/POST /heat-load-input`
- `GET /calculation`
- `GET /report`
- `POST /save-report`
- `GET /history`
- `GET /view_report/<calc_id>`
- `GET /edit_report/<calc_id>`

### Admin

- `GET /users`
- `POST /users/create`
- `POST /users/edit/<user_id>`
- `GET /reference`

### API

- `POST /api/calculate`
- `GET /api/defaults`

## Database

The app uses PostgreSQL through `psycopg2`.

Default database URL in code:

```text
postgresql://postgres:postgres@localhost:5432/heatload
```

Override with environment variable:

```powershell
$env:DATABASE_URL="postgresql://username:password@localhost:5432/heatload"
```

Optional secret key override:

```powershell
$env:SECRET_KEY="your-secret-key"
```

Database tables created automatically at startup:

- `users`
- `calculations`

## Setup

### 1. Create and activate a virtual environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Install missing runtime packages if not already present

The current code imports `psycopg2` and `python-dotenv`. If they are not installed in your environment, install them:

```powershell
pip install psycopg2-binary python-dotenv
```

### 4. Set database connection if needed

```powershell
$env:DATABASE_URL="postgresql://postgres:postgres@localhost:5432/heatload"
```

### 5. Run the app

```powershell
python app.py
```

Open:

```text
http://localhost:5000/login
```

## Demo Admin

When the app starts, it attempts to create this demo admin account:

- Username: `admin`
- Password: `admin123`

## Session Data Used By The App

The multi-step workflow stores data in Flask session:

- `user_id`
- `username`
- `name`
- `email`
- `role`
- `company`
- `login_time`
- `customer`
- `site_conditions`
- `heat_input`
- `current_calc_id`

## Calculation Summary

The current calculation engine combines:

- conduction / transmission load
- infiltration load
- product cooling load
- internal electrical load
- safety factor

Primary output fields:

- `transmission`
- `infiltration`
- `product`
- `internal`
- `safety`
- `total_kw`
- `total_tr`

## Report Flow

`/report` builds the report from session data and calculated results.

Report sections include:

- project details
- customer details
- basis of design
- refrigeration load summary
- chart
- disclaimer

`/save-report` stores:

- input JSON
- result JSON
- total kW
- project/customer metadata

## Files You Should Read First

- `app.py`
- `heatload/calculator.py`
- `heatload/database.py`
- `templates/report.html`
- `templates/user_management.html`
- `CODE_STRUCTURE_FLOW.md`

## Verification Documents In This Repo

- `CODE_STRUCTURE_FLOW.md`
- `USER_MANAGEMENT_VERIFICATION.md`

## Known Notes

- `requirements.txt` does not currently list every imported runtime package used by the app
- report calculations are prepared in more than one route and could be refactored into a shared helper later
- the app depends heavily on session state for the multi-step form flow

## Recommended Next Improvements

- update `requirements.txt` to include all runtime dependencies
- split `app.py` into Flask blueprints
- add automated tests for routes and database actions
- move repeated calculation preparation into shared helpers

## Current Status

README updated to match the current application structure and behavior as of 2026-04-06.
