"""
Flask Web Application for Heat Load Calculator with User Authentication
========================================================================
Features:
- User login/signup with PostgreSQL database
- Session management and protected routes
- JSON API endpoints for heat load calculations
- Dashboard with user profile and history
"""

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from functools import wraps
from heatload.calculator import HeatLoadCalculator
from heatload.database import init_db, create_user, create_user_full, verify_user, get_user_by_id, save_calculation, get_user_history, get_calculation_by_id, get_all_users, update_user_fields, delete_user
import json
import os
import re
from datetime import datetime

# ============================================================
# FLASK APP INITIALIZATION
# ============================================================

# Initialize Flask app with session support
app = Flask(__name__)

# Set secret key for session encryption (use environment variable in production)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')

# Configure session parameters
app.config['SESSION_COOKIE_HTTPONLY'] = True      # Prevent JavaScript access
app.config['SESSION_COOKIE_SECURE'] = False       # Set True for HTTPS in production
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'    # CSRF protection
app.config['PERMANENT_SESSION_LIFETIME'] = 3600   # Session lifetime: 1 hour

# Initialize calculator
calculator = HeatLoadCalculator()

# Initialize database
init_db()

# ============================================================
# DECORATOR: Login Required
# ============================================================

def login_required(f):
    """
    Decorator to protect routes requiring authentication.
    Redirects to login page if user is not authenticated.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """
    Decorator to protect routes requiring Admin role.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('role') != 'Admin':
            return "Unauthorized. Admin access required.", 403
        return f(*args, **kwargs)
    return decorated_function


# ============================================================
# ROUTE: Login Page & Authentication
# ============================================================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    Handle user login.
    GET: Display login form
    POST: Verify credentials and create session
    """
    if 'user_id' in session:
        return redirect(url_for('history'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember_me = request.form.get('rememberMe')
        
        if not username or not password:
            return render_template('login.html', error='Username and password required')
        
        result = verify_user(username, password)
        
        if result['success']:
            user = result['user']
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['name'] = user.get('name', user['username'])
            session['email'] = user['email']
            session['company'] = user['company']
            session['role'] = user.get('role', 'User')
            # Record login timestamp for display in the UI
            session['login_time'] = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
            
            if remember_me:
                session.permanent = True
            
            return redirect(url_for('history'))
        else:
            return render_template('login.html', error=result['message'])
    
    return render_template('login.html')


# ============================================================
# ROUTE: User Registration (Signup)
# ============================================================

@app.route('/signup', methods=['POST'])
def signup():
    """
    Handle user registration.
    """
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip()
    company = request.form.get('company', '').strip()
    password = request.form.get('password', '')
    confirm_password = request.form.get('confirm_password', '')
    
    if not username or not email or not password:
        return render_template('login.html', error='Username, email, and password required')
    
    if len(password) < 6:
        return render_template('login.html', error='Password must be at least 6 characters')
    
    if password != confirm_password:
        return render_template('login.html', error='Passwords do not match')
    
    result = create_user(username, password, email, company)
    
    if result['success']:
        return render_template('login.html', success='Account created! Please log in.')
    else:
        return render_template('login.html', error=result['message'])


# ============================================================
# ROUTE: User Logout
# ============================================================

@app.route('/logout')
def logout():
    """
    Clear user session and redirect to login page.
    """
    session.clear()
    return redirect(url_for('login'))


# ============================================================
# ROUTE: User Dashboard (Protected)
# ============================================================

# Dashboard removed per user request. Redirects now go to history.
@app.route('/profile')
@login_required
def profile():
    """
    User account details page.
    """
    user_id = session.get('user_id')
    user = get_user_by_id(user_id) if user_id else None

    if not user:
        user = {
            'username': session.get('username'),
            'email': session.get('email'),
            'company': session.get('company'),
            'created_at': None,
            'last_login': None
        }

    return render_template('profile.html', user=user, login_time=session.get('login_time'))


# ============================================================
# ROUTE: Customer Information (multi-step form example)
# ============================================================
@app.route('/customer', methods=['GET', 'POST'])
@login_required
def customer_information():
    """
    Display and handle the Customer Information form.
    GET: show form (prefilled from session if available)
    POST: validate input, save to session, and redirect to site conditions
    """
    error = None
    # Prefill from session if present
    data = session.get('customer', {})
    
    # Note: do not clear `current_calc_id` on GET here —
    # keeping it allows editing an existing saved report without creating a new one.

    if request.method == 'POST':
        customer_name = request.form.get('customer_name', '').strip()
        company_name = request.form.get('company_name', '').strip()
        contact_number = request.form.get('contact_number', '').strip()
        email_address = request.form.get('email_address', '').strip()
        project_name = request.form.get('project_name', '').strip()
        project_location = request.form.get('project_location', '').strip()

        # Simple email validation
        if email_address:
            if not re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", email_address):
                error = 'Please enter a valid email address.'

        if error:
            # Render the template again with the error and entered values
            return render_template('customer_information.html', data=request.form, error=error)

        # Save to session (or database as needed)
        session['customer'] = {
            'customerName': customer_name,
            'companyName': company_name,
            'contactNumber': contact_number,
            'emailAddress': email_address,
            'projectName': project_name,
            'projectLocation': project_location
        }

        return redirect(url_for('site_conditions'))

    return render_template('customer_information.html', data=data)

# ============================================================
# ROUTE: User Management (Admin Only)
# ============================================================

@app.route('/users')
@login_required
@admin_required
def users_list():
    """
    User Management Dashboard. Shows list of all users.
    Only accessible by Admin.
    """
    users = get_all_users()
    return render_template('user_management.html', users=users, current_user_id=session.get('user_id'))

@app.route('/users/create', methods=['POST'])
@login_required
@admin_required
def user_create():
    """
    Create a new user. Handle form submission from User Management page.
    """
    name = request.form.get('name', '').strip()
    phone = request.form.get('phone', '').strip()
    email = request.form.get('email', '').strip()
    password = request.form.get('password', '')
    reports_to = request.form.get('reports_to', '').strip()
    branch = request.form.get('branch', '').strip()
    role = request.form.get('role', 'User')
    department = request.form.get('department', '').strip()
    status = request.form.get('account_status', 'Active')
    
    if not name or not email or not password or not role or not branch:
        return "Missing required fields", 400
        
    result = create_user_full(
        email=email, password=password, name=name, phone=phone, 
        reports_to=reports_to, branch=branch, role=role,
        department=department, status=status
    )
    
    if result['success']:
        return redirect(url_for('users_list'))
    else:
        return result['message'], 400

@app.route('/users/edit/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def user_edit(user_id):
    """Update existing user details."""
    name = request.form.get('name', '').strip()
    phone = request.form.get('phone', '').strip()
    email = request.form.get('email', '').strip()
    branch = request.form.get('branch', '').strip()
    role = request.form.get('role', 'User')
    department = request.form.get('department', '').strip()
    employee_id = request.form.get('employee_id', '').strip()
    account_status = request.form.get('account_status', 'Active')

    if user_id == session.get('user_id') and account_status in ['Inactive', 'Remove']:
        return "Cannot deactivate or remove your own account", 400

    if account_status == 'Remove':
        delete_user(user_id)
        return redirect(url_for('users_list'))
    
    update_data = {
        'name': name,
        'phone_number': phone,
        'email': email,
        'branch': branch,
        'role': role,
        'department': department,
        'employee_id': employee_id,
        'account_status': account_status
    }
    
    update_user_fields(user_id, update_data)
    return redirect(url_for('users_list'))

@app.route('/site-conditions', methods=['GET', 'POST'])
@login_required
def site_conditions():
    """
    Display and handle the Site Conditions form.
    GET: show form (prefilled from session if available)
    POST: validate input, save to session, and redirect to next step
    """
    error = None
    data = session.get('site_conditions', {})

    if request.method == 'POST':
        # Extract fields from form
        room_name = request.form.get('room_name', '').strip()
        length_m = request.form.get('length_m', '')
        width_m = request.form.get('width_m', '')
        height_m = request.form.get('height_m', '')
        insulation_type = request.form.get('insulation_type', '')
        insulation_thickness = request.form.get('insulation_thickness', '')
        ambient_temp = request.form.get('ambient_temp', '')
        target_temp = request.form.get('target_temp', '')
        pulldown_temp = request.form.get('pulldown_temp', '')
        pulldown_time = request.form.get('pulldown_time', '')

        try:
            # Convert numeric fields
            length_m = float(length_m) if length_m else 0.0
            width_m = float(width_m) if width_m else 0.0
            height_m = float(height_m) if height_m else 0.0
            ambient_temp = float(ambient_temp) if ambient_temp else 0.0
            target_temp = float(target_temp) if target_temp else 0.0
            pulldown_temp = float(pulldown_temp) if pulldown_temp else 0.0
            pulldown_time = float(pulldown_time) if pulldown_time else 0.0
        except ValueError:
            error = 'Please enter valid numeric values for dimensions and temperatures.'

        if error:
            return render_template('site_conditions.html', data=request.form, error=error)

        # Save site conditions to session
        session['site_conditions'] = {
            'room_name': room_name,
            'length_m': length_m,
            'width_m': width_m,
            'height_m': height_m,
            'insulation_type': insulation_type,
            'insulation_thickness': insulation_thickness,
            'ambient_temp': ambient_temp,
            'target_temp': target_temp,
            'pulldown_temp': pulldown_temp,
            'pulldown_time': pulldown_time
        }

        # Redirect to the next step
        return redirect(url_for('heat_load_input'))

    # GET: render the form with any saved data
    return render_template('site_conditions.html', data=data)


# ============================================================
# ROUTE: Home / Calculator (Protected)
# ============================================================

@app.route('/')
def index():
    """
    Root route.
    - If the user is authenticated, redirect to the history page (home).
    - Otherwise redirect to the login page.
    """
    if 'user_id' in session:
        return redirect(url_for('history'))
    return redirect(url_for('login'))


# ============================================================
# Additional pages (placeholders)
# ============================================================


@app.route('/heat-load-input', methods=['GET', 'POST'])
@login_required
def heat_load_input():
    """
    Heat Load Input page - Handles the main parameters for calculations.
    """
    # Load product database for the searchable dropdown
    data_path = os.path.join(app.static_folder, 'data', 'reference_data.json')
    perishables = {}
    try:
        with open(data_path, 'r') as f:
            ref = json.load(f)
            perishables = ref.get('perishable_products', {})
    except Exception as e:
        print(f"Error loading products for input: {e}")

    customer = session.get('customer', {})
    site = session.get('site_conditions', {})
    heat_input = session.get('heat_input', {})

    if request.method == 'POST':
        # Collect new fields from form
        form_data = {
            'light_load': request.form.get('light_load', '0'),
            'motor_load': request.form.get('motor_load', '0'),
            'num_people': request.form.get('num_people', '0'),
            'product_category': request.form.get('product_category', ''),
            'product_type': request.form.get('product_type', ''),
            'sh_above': request.form.get('sh_above', '0'),
            'sh_below': request.form.get('sh_below', '0'),
            'incoming_temp': request.form.get('incoming_temp', '0'),
            'final_temp': request.form.get('final_temp', '0'),
            'product_weight': request.form.get('product_weight', '0'),
            'product_fulldown_hours': request.form.get('product_fulldown_hours', '0'),
            'daily_turnaround': request.form.get('daily_turnaround', '0'),
            'openings_per_day': request.form.get('openings_per_day', '0'),
            'air_changes': request.form.get('air_changes', '0'),
            'room_temp_f': request.form.get('room_temp_f', '0'),
            'rh_percent': request.form.get('rh_percent', '0'),
            'safety_factor': request.form.get('safety_factor', '0'),
            'compressor_run_time': request.form.get('compressor_run_time', '0')
        }
        session['heat_input'] = form_data
        return redirect(url_for('calculation'))

    return render_template('heat_load_input.html', 
                          customer=customer, 
                          site=site, 
                          data=heat_input,
                          products=perishables)


@app.route('/calculation')
@login_required
def calculation():
    """Calculation results / steps page showing detailed breakdown."""
    from heatload.calculator import HeatLoadCalculator
    
    site = session.get('site_conditions', {})
    heat_input = session.get('heat_input', {})
    
    if not site:
        return redirect(url_for('site_conditions'))

    # Calculate room volume (m3)
    length = float(site.get('length_m', 0))
    width = float(site.get('width_m', 0))
    height = float(site.get('height_m', 0))
    room_vol = length * width * height

    # Prepare input for the engine
    calc_data = {
        'surfaces': [
            {'name': 'Walls', 'area': (length + width) * 2 * height, 'u_value': 0.3},
            {'name': 'Roof', 'area': length * width, 'u_value': 0.25}
        ],
        'indoor_temp': float(site.get('target_temp', 2.0)), 
        'outdoor_temp': float(site.get('ambient_temp', 35.0)),
        'room_volume': room_vol,
        'air_changes': float(heat_input.get('air_changes', 0)),
        'room_temp_f': float(heat_input.get('room_temp_f', 0)),
        'rh_percent': float(heat_input.get('rh_percent', 0)),
        'product_weight': float(heat_input.get('product_weight', 0)),
        'sh_above': float(heat_input.get('sh_above', 0.8)),
        'sh_below': float(heat_input.get('sh_below', 0.4)),
        'incoming_temp': float(heat_input.get('incoming_temp', 0)),
        'final_temp': float(heat_input.get('final_temp', 0)),
        'product_fulldown_hours': float(heat_input.get('product_fulldown_hours', 0)),
        'daily_turnaround': float(heat_input.get('daily_turnaround', 0)),
        'light_load': float(heat_input.get('light_load', 0)),
        'motor_load': float(heat_input.get('motor_load', 0)),
        'num_people': int(heat_input.get('num_people', 0)),
        'safety_factor': float(heat_input.get('safety_factor', 10)),
        'compressor_capacity_kw': float(heat_input.get('compressor_capacity_kw', 0))
    }

    engine = HeatLoadCalculator()
    results = engine.calculate_detailed_load(calc_data)
    results['room_volume'] = round(room_vol, 2)

    return render_template('calculation.html', results=results)


# /*-- Equipment route disabled: not required --*/
# /*--
# @app.route('/equipment')
# @login_required
# def equipment():
#     """Equipment selection / recommendation page placeholder."""
#     return render_template('equipment.html')
# --*/


@app.route('/reference')
@login_required
@admin_required
def reference():
    """Reference materials and help page with data from JSON."""
    data_path = os.path.join(app.static_folder, 'data', 'reference_data.json')
    try:
        with open(data_path, 'r') as f:
            reference_data = json.load(f)
    except Exception as e:
        print(f"Error loading reference data: {e}")
        reference_data = {}
        
    return render_template('reference.html', ref=reference_data)


@app.route('/report')
@login_required
def report():
    """Detailed professional report page showing full breakdown and chart."""
    site = session.get('site_conditions', {})
    heat_input = session.get('heat_input', {})
    customer = session.get('customer', {})
    
    # Calculate room volume (m3)
    length = float(site.get('length_m', 0))
    width = float(site.get('width_m', 0))
    height = float(site.get('height_m', 0))
    room_vol = length * width * height

    # Prepare calculation data
    calc_data = {
        'surfaces': [
            {'name': 'Walls', 'area': (length + width) * 2 * height, 'u_value': 0.3},
            {'name': 'Roof', 'area': length * width, 'u_value': 0.25}
        ],
        'indoor_temp': float(site.get('target_temp', 2.0)), 
        'outdoor_temp': float(site.get('ambient_temp', 35.0)),
        'room_volume': room_vol,
        'air_changes': float(heat_input.get('air_changes', 0)),
        'room_temp_f': float(heat_input.get('room_temp_f', 0)),
        'rh_percent': float(heat_input.get('rh_percent', 0)),
        'product_weight': float(heat_input.get('product_weight', 0)),
        'sh_above': float(heat_input.get('sh_above', 0.8)),
        'sh_below': float(heat_input.get('sh_below', 0.4)),
        'incoming_temp': float(heat_input.get('incoming_temp', 0)),
        'final_temp': float(heat_input.get('final_temp', 0)),
        'product_fulldown_hours': float(heat_input.get('product_fulldown_hours', 0)),
        'daily_turnaround': float(heat_input.get('daily_turnaround', 0)),
        'light_load': float(heat_input.get('light_load', 0)),
        'motor_load': float(heat_input.get('motor_load', 0)),
        'num_people': int(heat_input.get('num_people', 0)),
        'safety_factor': float(heat_input.get('safety_factor', 10)),
        'compressor_capacity_kw': float(heat_input.get('compressor_capacity_kw', 0))
    }

    engine = HeatLoadCalculator()
    results = engine.calculate_detailed_load(calc_data)
    results['room_volume'] = round(room_vol, 2)
    
    # Add BTU/hr conversions (1 kW = 3412.14 BTU/hr)
    results_btu = {
        'transmission': round(results['transmission'] * 3412.14, 2),
        'infiltration': round(results['infiltration'] * 3412.14, 2),
        'product': round(results['product'] * 3412.14, 2),
        'internal': round(results['internal'] * 3412.14, 2),
        'safety': round(results['safety'] * 3412.14, 2),
        'total_without_safety': round((results['total_kw'] - results['safety']) * 3412.14, 2),
        'total_with_safety': round(results['total_kw'] * 3412.14, 2)
    }


    # Format application reference like HTL001.
    actual_calc_id = session.get('current_calc_id')
    try:
        ref_no = f"HTL{int(actual_calc_id):03d}"
    except (TypeError, ValueError):
        ref_no = "HTL001"

    meta = {
        'ref_no': ref_no,
        'date': datetime.now().strftime('%d-%m-%Y'),
        'submitted_by': session.get('username', 'User')
    }

    return render_template('report.html', 
                           customer=customer, 
                           site=site, 
                           heat_input=heat_input, 
                           results=results,
                           meta=meta,
                           calc_id=session.get('current_calc_id'))

@app.route('/save-report', methods=['POST'])
@login_required
def save_report():
    """Explicitly save the current calculation in session to history."""
    site = session.get('site_conditions', {})
    heat_input = session.get('heat_input', {})
    customer = session.get('customer', {})
    user_id = session.get('user_id')

    if not user_id or not site:
        return redirect(url_for('customer_information'))

    # Reconnect calculator to exact outputs for DB save
    length = float(site.get('length_m', 0))
    width = float(site.get('width_m', 0))
    height = float(site.get('height_m', 0))
    room_vol = length * width * height

    calc_data = {
        'surfaces': [
            {'name': 'Walls', 'area': (length + width) * 2 * height, 'u_value': 0.3},
            {'name': 'Roof', 'area': length * width, 'u_value': 0.25}
        ],
        'indoor_temp': float(site.get('target_temp', 2.0)), 
        'outdoor_temp': float(site.get('ambient_temp', 35.0)),
        'room_volume': room_vol,
        'air_changes': float(heat_input.get('air_changes', 0)),
        'room_temp_f': float(heat_input.get('room_temp_f', 0)),
        'rh_percent': float(heat_input.get('rh_percent', 0)),
        'product_weight': float(heat_input.get('product_weight', 0)),
        'sh_above': float(heat_input.get('sh_above', 0.8)),
        'sh_below': float(heat_input.get('sh_below', 0.4)),
        'incoming_temp': float(heat_input.get('incoming_temp', 0)),
        'final_temp': float(heat_input.get('final_temp', 0)),
        'product_fulldown_hours': float(heat_input.get('product_fulldown_hours', 0)),
        'daily_turnaround': float(heat_input.get('daily_turnaround', 0)),
        'light_load': float(heat_input.get('light_load', 0)),
        'motor_load': float(heat_input.get('motor_load', 0)),
        'num_people': int(heat_input.get('num_people', 0)),
        'safety_factor': float(heat_input.get('safety_factor', 10)),
        'compressor_capacity_kw': float(heat_input.get('compressor_capacity_kw', 0))
    }

    from heatload.calculator import HeatLoadCalculator
    engine = HeatLoadCalculator()
    results = engine.calculate_detailed_load(calc_data)
    results['room_volume'] = round(room_vol, 2)

    all_inputs = {
        'customer': customer,
        'site': site,
        'heat_input': heat_input
    }
    
    from heatload.database import update_calculation
    current_calc_id = session.get('current_calc_id')
    
    if current_calc_id:
        update_calculation(
            current_calc_id,
            user_id,
            customer.get('projectName', 'Unnamed Project'),
            customer.get('customerName', 'Unknown Customer'),
            customer.get('contactNumber', 'N/A'),
            all_inputs,
            results
        )
    else:
        calc_id = save_calculation(
            user_id, 
            customer.get('projectName', 'Unnamed Project'),
            customer.get('customerName', 'Unknown Customer'),
            customer.get('contactNumber', 'N/A'),
            all_inputs,
            results
        )
        session['current_calc_id'] = calc_id
    
    return redirect(url_for('report'))

@app.route('/edit_report/<int:calc_id>')
@login_required
def edit_report(calc_id):
    """Load an existing report into session for editing."""
    calc = get_calculation_by_id(calc_id)
    
    # Check authorization
    is_admin = session.get('role') == 'Admin'
    if not calc or (not is_admin and calc['user_id'] != session.get('user_id')):
        return "Unauthorized or report not found", 403
        
    import json
    inputs = json.loads(calc['inputs_json'])
    
    # Pre-fill session
    session['customer'] = inputs.get('customer', {})
    session['site_conditions'] = inputs.get('site', {})
    session['heat_input'] = inputs.get('heat_input', {})
    session['current_calc_id'] = calc_id
    
    return redirect(url_for('customer_information'))


@app.route('/history')
@login_required
def history():
    """Display history of past calculations for the current user (or all for Admin)."""
    user_id = session.get('user_id')
    is_admin = session.get('role') == 'Admin'

    history_records = get_user_history(user_id, admin_override=is_admin)

    per_page = 10
    try:
        page = max(int(request.args.get('page', 1)), 1)
    except ValueError:
        page = 1

    total_records = len(history_records)
    total_pages = max((total_records + per_page - 1) // per_page, 1)
    if page > total_pages:
        page = total_pages

    start_index = (page - 1) * per_page
    end_index = start_index + per_page
    paginated_history = history_records[start_index:end_index]

    return render_template(
        'history.html',
        history=paginated_history,
        is_admin=is_admin,
        page=page,
        total_pages=total_pages,
        total_records=total_records
    )


@app.route('/view_report/<int:calc_id>')
@login_required
def view_report(calc_id):
    """View a specific historical calculation report."""
    calc = get_calculation_by_id(calc_id)
    
    # Check authorization: Admin can view any, otherwise must match user_id
    is_admin = session.get('role') == 'Admin'
    if not calc or (not is_admin and calc['user_id'] != session.get('user_id')):
        return "Unauthorized or report not found", 403
    
    import json
    inputs = json.loads(calc['inputs_json'])
    results = json.loads(calc['results_json'])
    
    # Format for template
    customer = inputs.get('customer', {})
    site = inputs.get('site', {})
    heat_input = inputs.get('heat_input', {})
    
    # Calculate BTU values
    results_btu = {
        'transmission': round(results['transmission'] * 3412.14, 2),
        'infiltration': round(results['infiltration'] * 3412.14, 2),
        'product': round(results['product'] * 3412.14, 2),
        'internal': round(results['internal'] * 3412.14, 2),
        'safety': round(results['safety'] * 3412.14, 2),
        'total_without_safety': round((results['total_kw'] - results['safety']) * 3412.14, 2),
        'total_with_safety': round(results['total_kw'] * 3412.14, 2)
    }

    meta = {
        'ref_no': f"HTL{int(calc['id']):03d}",
        'date': datetime.strptime(calc['calc_date'], '%Y-%m-%d %H:%M:%S').strftime('%d-%m-%Y') if calc['calc_date'] else "N/A",
        'submitted_by': session.get('username', 'User')
    }

    return render_template('report.html', 
                           customer=customer, 
                           site=site, 
                           heat_input=heat_input, 
                           results=results,
                           results_btu=results_btu,
                           meta=meta,
                           calc_id=calc_id)


# ============================================================
# API ROUTE: Calculate Heat Load (Protected)
# ============================================================

@app.route('/api/calculate', methods=['POST'])
@login_required
def api_calculate():
    """
    API endpoint to calculate heat load from JSON input.
    Protected route - requires authentication.
    """
    try:
        data = request.get_json()
        
        if not data or 'surfaces' not in data or 'room_volume' not in data:
            return jsonify({'error': 'Missing required fields'}), 400
        
        surfaces = data.get('surfaces', [])
        room_volume = float(data.get('room_volume', 100))
        ach = float(data.get('ach', 2))
        indoor_temp = float(data.get('indoor_temp', 22))
        outdoor_temp = float(data.get('outdoor_temp', -5))
        num_people = int(data.get('num_people', 0))
        lighting_watts = float(data.get('lighting_watts', 0))
        equipment_watts = float(data.get('equipment_watts', 0))
        
        result = calculator.calculate_total_heatload(
            surfaces, room_volume, ach, indoor_temp, outdoor_temp,
            num_people, lighting_watts, equipment_watts
        )
        
        result['username'] = session.get('username')
        return jsonify(result)
    
    except (ValueError, TypeError) as e:
        return jsonify({'error': f'Invalid input: {str(e)}'}), 400
    except Exception as e:
        return jsonify({'error': f'Calculation error: {str(e)}'}), 500


@app.route('/api/defaults', methods=['GET'])
def api_defaults():
    """
    API endpoint to provide default values for a typical office space.
    """
    defaults = {
        "room_volume": 100,
        "ach": 2,
        "indoor_temp": 22,
        "outdoor_temp": -5,
        "num_people": 5,
        "lighting_watts": 500,
        "equipment_watts": 200,
        "surfaces": [
            {"name": "Exterior Wall", "area": 50, "u_value": 0.3},
            {"name": "Window", "area": 10, "u_value": 2.5},
            {"name": "Roof", "area": 100, "u_value": 0.25},
            {"name": "Floor", "area": 100, "u_value": 0.4}
        ]
    }
    return jsonify(defaults)


if __name__ == '__main__':
    # Create demo user on first run
    result = create_user('admin', 'admin123', 'admin@haier.com', 'Haier Admin')
    
    if result['success']:
        print("✓ Demo user 'admin' created")
    
    print("\n" + "="*60)
    print("Heat Load Calculator - Starting Server")
    print("="*60)
    print("✓ Login URL: http://localhost:5000/login")
    print("✓ Demo Username: admin")
    print("✓ Demo Password: admin123")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)

