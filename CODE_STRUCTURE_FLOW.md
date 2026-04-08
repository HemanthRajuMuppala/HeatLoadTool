# Code Structure And Flow Chart

Date: 2026-04-06

## 1. Project Structure

```text
Main Heatload/
|-- app.py
|-- requirements.txt
|-- README.md
|-- USER_MANAGEMENT_VERIFICATION.md
|-- CODE_STRUCTURE_FLOW.md
|-- heatload/
|   |-- __init__.py
|   |-- calculator.py
|   `-- database.py
|-- templates/
|   |-- base_app.html
|   |-- login.html
|   |-- profile.html
|   |-- customer_information.html
|   |-- site_conditions.html
|   |-- heat_load_input.html
|   |-- calculation.html
|   |-- report.html
|   |-- history.html
|   |-- reference.html
|   `-- user_management.html
`-- static/
    |-- css/
    |-- data/
    `-- img/
```

## 2. Main Code Responsibility

- `app.py`
  Main Flask application.
  Contains route handling, session flow, page navigation, report save/view logic, and admin pages.

- `heatload/calculator.py`
  Contains the heat load calculation engine.
  Handles transmission load, infiltration load, product load, internal load, safety factor, TR, and total kW.

- `heatload/database.py`
  Handles PostgreSQL database access.
  Manages users, login verification, report history, report save/update, and user deletion.

- `templates/*.html`
  Frontend pages rendered by Flask/Jinja.

- `static/data/reference_data.json`
  Reference data source used by input/reference pages.

## 3. Start To End Application Flow

```mermaid
flowchart TD
    A[Start app.py] --> B[Flask app created]
    B --> C[init_db]
    C --> D[Users and calculations tables ready]
    D --> E[User opens app]
    E --> F{Logged in?}
    F -- No --> G[Login page]
    F -- Yes --> H[History page]

    G --> I[POST login]
    I --> J[verify_user in database.py]
    J --> K{Valid and active?}
    K -- No --> G
    K -- Yes --> L[Session created]
    L --> H

    H --> M[Customer Information]
    M --> N[Site Conditions]
    N --> O[Heat Load Input]
    O --> P[Calculation]
    P --> Q[Report]
    Q --> R{Save report?}
    R -- Yes --> S[save_report]
    S --> T[save_calculation or update_calculation]
    T --> U[History updated]
    U --> V[View report or edit report later]
    R -- No --> V
```

## 4. Detailed User Flow

### 4.1 Authentication Flow

```mermaid
flowchart TD
    A[/login GET/] --> B[Render login.html]
    B --> C[/login POST/]
    C --> D[database.verify_user]
    D --> E{User exists?}
    E -- No --> F[Show error]
    E -- Yes --> G{Account active?}
    G -- No --> H[Show inactive message]
    G -- Yes --> I{Password correct?}
    I -- No --> J[Show password error]
    I -- Yes --> K[Set session user_id role username etc]
    K --> L[Redirect to /history]
```

### 4.2 Main Report Creation Flow

```mermaid
flowchart TD
    A[/customer/] --> B[Save customer data in session]
    B --> C[/site-conditions/]
    C --> D[Save site data in session]
    D --> E[/heat-load-input/]
    E --> F[Save heat input data in session]
    F --> G[/calculation/]
    G --> H[HeatLoadCalculator.calculate_detailed_load]
    H --> I[Render calculation.html]
    I --> J[/report/]
    J --> K[Recalculate results for report]
    K --> L[Render report.html]
    L --> M[/save-report/]
    M --> N[Save or update DB record]
    N --> O[/history/]
```

### 4.3 History And Report Reopen Flow

```mermaid
flowchart TD
    A[/history/] --> B[get_user_history]
    B --> C[Render history.html]
    C --> D[/view_report/<id>/]
    D --> E[get_calculation_by_id]
    E --> F[Render report.html from saved JSON]

    C --> G[/edit_report/<id>/]
    G --> H[get_calculation_by_id]
    H --> I[Load saved JSON into session]
    I --> J[Redirect to /customer]
    J --> K[User edits full flow again]
```

### 4.4 Admin User Management Flow

```mermaid
flowchart TD
    A[/users/] --> B[get_all_users]
    B --> C[Render user_management.html]
    C --> D[Create user]
    C --> E[Edit user]

    D --> F[/users/create POST/]
    F --> G[create_user_full]
    G --> H[User saved in users table]

    E --> I[/users/edit/<id> POST/]
    I --> J{Status value}
    J -- Active --> K[update_user_fields]
    J -- Inactive --> L[update_user_fields with account_status]
    J -- Remove --> M[delete_user]
    M --> N[Delete user reports first]
    N --> O[Delete user]
```

## 5. Route Grouping In app.py

### Public / Entry

- `/`
- `/login`
- `/signup`
- `/logout`

### User Pages

- `/profile`
- `/customer`
- `/site-conditions`
- `/heat-load-input`
- `/calculation`
- `/report`
- `/save-report`
- `/history`
- `/view_report/<calc_id>`
- `/edit_report/<calc_id>`

### Admin Pages

- `/users`
- `/users/create`
- `/users/edit/<user_id>`
- `/reference`

### API

- `/api/calculate`
- `/api/defaults`

## 6. Data Flow Between Layers

```mermaid
flowchart LR
    A[Browser UI] --> B[Flask routes in app.py]
    B --> C[Session storage]
    B --> D[calculator.py]
    B --> E[database.py]
    E --> F[(PostgreSQL)]
    B --> G[Templates]
    G --> A
```

## 7. Session Data Structure

The app mainly moves through multi-step forms using Flask session.

- `session['user_id']`
- `session['username']`
- `session['name']`
- `session['email']`
- `session['role']`
- `session['company']`
- `session['login_time']`
- `session['customer']`
- `session['site_conditions']`
- `session['heat_input']`
- `session['current_calc_id']`

## 8. Database Structure

### `users` table

- `id`
- `username`
- `password`
- `email`
- `company`
- `created_at`
- `last_login`
- `name`
- `phone_number`
- `reports_to`
- `branch`
- `role`
- `department`
- `employee_id`
- `account_status`

### `calculations` table

- `id`
- `user_id`
- `project_name`
- `customer_name`
- `customer_contact`
- `calc_date`
- `inputs_json`
- `results_json`
- `total_kw`

## 9. Calculation Engine Flow

```mermaid
flowchart TD
    A[Input data] --> B[calculate_conduction]
    A --> C[calculate_infiltration]
    A --> D[calculate_product_load]
    A --> E[internal load calculation]
    B --> F[Base total]
    C --> F
    D --> F
    E --> F
    F --> G[Apply safety factor]
    G --> H[Compute total kW]
    H --> I[Compute total TR]
    I --> J[Return results dict]
```

## 10. Template Flow

- `base_app.html`
  Shared layout and navigation shell.

- `login.html`
  Login/signup screen.

- `customer_information.html`
  Step 1 input page.

- `site_conditions.html`
  Step 2 input page.

- `heat_load_input.html`
  Step 3 input page.

- `calculation.html`
  Shows calculation output before final report.

- `report.html`
  Final printable report.

- `history.html`
  Saved report listing.

- `user_management.html`
  Admin user create/edit page.

- `reference.html`
  Admin reference page based on JSON data.

## 11. Current Verified User Management Logic

- Create user from modal
- Edit user fields from modal
- Status dropdown supports:
  - `Active`
  - `Inactive`
  - `Remove`
- `Remove` deletes:
  - user record
  - saved calculations for that user
- Current logged-in admin cannot set own account to inactive or remove

## 12. Notes From Code Check

- Overall structure is centered in `app.py`
- Business logic is split reasonably into:
  - `calculator.py`
  - `database.py`
- Main app flow depends heavily on Flask session state
- Report pages often recalculate from session instead of only reading DB
- README is older than the current app structure and does not fully match current files/routes

## 13. Recommended Future Refactor

- Split `app.py` into blueprints:
  - auth
  - calculator flow
  - history/report
  - admin
- Move repeated report calculation preparation into one shared helper
- Add service layer between routes and database/calculator
- Add automated route and database tests
- Refresh `README.md` to match the current project structure
