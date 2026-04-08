# ============================================================================
# database.py - PostgreSQL Database Management for User Authentication
# ============================================================================
# This module handles database initialization, user creation, and credential
# verification for the heat-load calculator application using PostgreSQL.
# ============================================================================

import psycopg2
from psycopg2.extras import RealDictCursor
import os
import hashlib
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# Database URL from environment or default
DATABASE_URL = os.environ.get('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/heatload')

def get_db_connection():
    """
    Create and return a PostgreSQL database connection.
    Enables RealDictCursor factory to return results as dictionaries.
    
    Returns:
        psycopg2.extensions.connection: Database connection object
    """
    conn = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
    return conn


def init_db():
    """
    Initialize the database and create the tables if they don't exist.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create users table with all necessary fields
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username VARCHAR(255) UNIQUE NOT NULL,
            password TEXT NOT NULL,
            email VARCHAR(255),
            company TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP,
            name TEXT,
            phone_number TEXT,
            reports_to TEXT,
            branch TEXT,
            role TEXT DEFAULT 'User',
            department TEXT,
            employee_id TEXT,
            account_status TEXT DEFAULT 'Active'
        )
    ''')

    # Create calculations table for history
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS calculations (
            id SERIAL PRIMARY KEY,
            user_id INTEGER,
            project_name TEXT,
            customer_name TEXT,
            customer_contact TEXT,
            calc_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            inputs_json TEXT,
            results_json TEXT,
            total_kw REAL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✓ PostgreSQL Database initialized successfully")

def update_calculation(calc_id, user_id, project_name, customer_name, customer_contact, inputs, results):
    """Update an existing calculation record in the database."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE calculations 
            SET project_name = %s, 
                customer_name = %s, 
                customer_contact = %s, 
                inputs_json = %s, 
                results_json = %s, 
                total_kw = %s,
                calc_date = CURRENT_TIMESTAMP
            WHERE id = %s AND (user_id = %s OR EXISTS (SELECT 1 FROM users WHERE id = %s AND role = 'Admin'))
        ''', (project_name, customer_name, customer_contact, json.dumps(inputs), json.dumps(results), results.get('total_kw', 0), calc_id, user_id, user_id))
        conn.commit()
        updated = cursor.rowcount > 0
        conn.close()
        return updated
    except Exception as e:
        print(f"Error updating calculation: {str(e)}")
        return False

def save_calculation(user_id, project_name, customer_name, customer_contact, inputs, results):
    """Save a calculation record to the database."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO calculations (user_id, project_name, customer_name, customer_contact, inputs_json, results_json, total_kw)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        ''', (user_id, project_name, customer_name, customer_contact, json.dumps(inputs), json.dumps(results), results.get('total_kw', 0)))
        
        calc_id = cursor.fetchone()['id']
        conn.commit()
        conn.close()
        return calc_id
    except Exception as e:
        print(f"Error saving calculation: {str(e)}")
        return None

def get_user_history(user_id, admin_override=False):
    """
    Retrieve all calculations for a specific user.
    If admin_override is True, retrieves ALL calculations for all users in the system.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if admin_override:
            cursor.execute('''
                SELECT c.*, u.name as submitter_name, u.username as submitter_username 
                FROM calculations c
                LEFT JOIN users u ON c.user_id = u.id
                ORDER BY c.calc_date DESC
            ''')
        else:
            cursor.execute('''
                SELECT c.*, u.name as submitter_name, u.username as submitter_username
                FROM calculations c
                LEFT JOIN users u ON c.user_id = u.id
                WHERE c.user_id = %s 
                ORDER BY c.calc_date DESC
            ''', (user_id,))
            
        rows = cursor.fetchall()
        conn.close()
        
        # Convert datetime objects to string format for templates
        history = []
        for row in rows:
            record = dict(row)
            if record['calc_date']:
                record['calc_date'] = record['calc_date'].strftime('%Y-%m-%d %H:%M:%S')
            history.append(record)
            
        return history
    except Exception as e:
        print(f"Error fetching history: {str(e)}")
        return []

def get_calculation_by_id(calc_id):
    """Retrieve a single calculation by its ID."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM calculations WHERE id = %s', (calc_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            record = dict(row)
            if record['calc_date']:
                record['calc_date'] = record['calc_date'].strftime('%Y-%m-%d %H:%M:%S')
            return record
        return None
    except Exception as e:
        print(f"Error fetching calculation: {str(e)}")
        return None


def hash_password(password):
    """
    Hash a password using SHA-256 algorithm.
    """
    return hashlib.sha256(password.encode()).hexdigest()


def create_user(username, password, email, company):
    """
    Create a new user account in the database.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        hashed_pw = hash_password(password)
        
        cursor.execute('''
            INSERT INTO users (username, password, email, company)
            VALUES (%s, %s, %s, %s)
            RETURNING id
        ''', (username, hashed_pw, email, company))
        
        user_id = cursor.fetchone()['id']
        conn.commit()
        conn.close()
        
        return {
            'success': True,
            'message': f'User "{username}" created successfully',
            'user_id': user_id
        }
    except psycopg2.IntegrityError:
        return {
            'success': False,
            'message': f'Username "{username}" already exists',
            'user_id': None
        }
    except Exception as e:
        return {
            'success': False,
            'message': f'Error creating user: {str(e)}',
            'user_id': None
        }

def create_user_full(email, password, name, phone, reports_to, branch, role, department, status):
    """
    Create a new user with all management fields.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        hashed_pw = hash_password(password)
        username = email 
        
        cursor.execute('''
            INSERT INTO users (
                username, password, email, name, phone_number,
                reports_to, branch, role, department, account_status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        ''', (username, hashed_pw, email, name, phone, reports_to, branch, role, department, status))

        user_id = cursor.fetchone()['id']

        auto_employee_id = f"EMP{int(user_id):03d}"
        cursor.execute(
            'UPDATE users SET employee_id = %s WHERE id = %s',
            (auto_employee_id, user_id)
        )
        conn.commit()
        conn.close()
        
        return {
            'success': True,
            'message': f'User "{name}" created successfully',
            'user_id': user_id
        }
    except psycopg2.IntegrityError:
        return {
            'success': False,
            'message': f'A user with email "{email}" already exists',
            'user_id': None
        }
    except Exception as e:
        return {
            'success': False,
            'message': f'Error creating user: {str(e)}',
            'user_id': None
        }


def verify_user(username, password):
    """
    Verify user credentials by comparing provided password with stored hash.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM users WHERE username = %s OR email = %s', (username, username))
        user = cursor.fetchone()
        
        if not user:
            conn.close()
            return {
                'success': False,
                'user': None,
                'message': 'Username/Email not found'
            }
            
        user_dict = dict(user)
        if user_dict.get('account_status') == 'Inactive':
            conn.close()
            return {
                'success': False,
                'user': None,
                'message': 'Account is inactive. Please contact your administrator.'
            }
        
        hashed_pw = hash_password(password)
        if user['password'] != hashed_pw:
            conn.close()
            return {
                'success': False,
                'user': None,
                'message': 'Incorrect password'
            }
        
        cursor.execute(
            'UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = %s',
            (user['id'],)
        )
        conn.commit()
        conn.close()
        
        # Format datetimes
        if user_dict.get('created_at'):
            user_dict['created_at'] = user_dict['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        if user_dict.get('last_login'):
            user_dict['last_login'] = user_dict['last_login'].strftime('%Y-%m-%d %H:%M:%S')
            
        return {
            'success': True,
            'user': user_dict,
            'message': 'Authentication successful'
        }
    except Exception as e:
        return {
            'success': False,
            'user': None,
            'message': f'Error verifying user: {str(e)}'
        }


def get_user_by_id(user_id):
    """Retrieve user information by user ID."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, username, email, company, created_at, last_login, name, phone_number, reports_to, branch, role, department, employee_id, account_status FROM users WHERE id = %s', (user_id,))
        user = cursor.fetchone()
        conn.close()
        
        if user:
            user_dict = dict(user)
            if user_dict.get('created_at'):
                user_dict['created_at'] = user_dict['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            if user_dict.get('last_login'):
                user_dict['last_login'] = user_dict['last_login'].strftime('%Y-%m-%d %H:%M:%S')
            return user_dict
        return None
    except Exception as e:
        print(f"Error fetching user: {str(e)}")
        return None

def get_all_users():
    """Retrieve all users in the system."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, username, email, created_at, last_login, name, phone_number, reports_to, branch, role, department, employee_id, account_status FROM users ORDER BY created_at DESC')
        users = cursor.fetchall()
        conn.close()
        
        users_list = []
        for u in users:
            u_dict = dict(u)
            if u_dict.get('created_at'):
                u_dict['created_at'] = u_dict['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            if u_dict.get('last_login'):
                u_dict['last_login'] = u_dict['last_login'].strftime('%Y-%m-%d %H:%M:%S')
            users_list.append(u_dict)
            
        return users_list
    except Exception as e:
        print(f"Error fetching all users: {str(e)}")
        return []

def update_user_fields(user_id, update_data):
    """Update general fields for a user."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        fields = []
        values = []
        for key, value in update_data.items():
            if key in ['name', 'phone_number', 'email', 'reports_to', 'branch', 'role', 'department', 'employee_id', 'account_status']:
                fields.append(f"{key} = %s")
                values.append(value)
                
        if not fields:
            return False
            
        values.append(user_id)
        query = f"UPDATE users SET {', '.join(fields)} WHERE id = %s"
        
        cursor.execute(query, tuple(values))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error updating user fields: {str(e)}")
        return False

def delete_user(user_id):
    """Delete a user and any saved calculations linked to that user."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM calculations WHERE user_id = %s", (user_id,))
        cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))

        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted
    except Exception as e:
        print(f"Error deleting user: {str(e)}")
        return False

def update_last_login(user_id):
    """
    Update the last_login timestamp for a user.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            'UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = %s',
            (user_id,)
        )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error updating last_login: {str(e)}")
        return False
