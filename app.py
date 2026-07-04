from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_file
from flask_mysqldb import MySQL
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
import os
import random
import string
from datetime import datetime, timedelta
from decimal import Decimal  # ADD THIS IMPORT AT TOP
import MySQLdb.cursors
import io
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from report_generator import (
    generate_staff_report,
    generate_children_with_parents_report,
    generate_fees_payment_report,
    generate_parent_children_report,
    generate_staff_children_report
)
from datewise_feedback_routes import register as register_datewise_feedback

# ============================================================
# APP CONFIGURATION
# ============================================================
app = Flask(__name__)
app.secret_key = 'childcare-management-secret-key-2026-secure'

# MySQL Configuration
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'ramadevi'  # Change this to your MySQL password
app.config['MYSQL_DB'] = 'childrencare_db'
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

# Mail Configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'ramaramadevi279@gmail.com'  # Change this
app.config['MAIL_PASSWORD'] = 'kamsujpqwkjkqkbo'  # Change this
app.config['MAIL_DEFAULT_SENDER'] = 'your-email@gmail.com'

# File Upload Configuration
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf'}

mysql = MySQL(app)
mail = Mail(app)

# Register datewise report + feedback blueprint
register_datewise_feedback(app, mysql)

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def generate_otp():
    """Generate 6-digit OTP"""
    return ''.join(random.choices(string.digits, k=6))

def generate_receipt_id():
    """Generate unique receipt ID"""
    return 'RCP-' + datetime.now().strftime('%Y%m%d') + '-' + ''.join(random.choices(string.digits, k=4))

def get_db_connection():
    """Get database cursor"""
    return mysql.connection.cursor(MySQLdb.cursors.DictCursor)

# ============================================================
# AUTHENTICATION DECORATORS
# ============================================================

def login_required(f):
    """Decorator to require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'loggedin' not in session:
            flash('Please login to access this page', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorator to require admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'loggedin' not in session or session.get('role') != 'admin':
            flash('Admin access required', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def staff_required(f):
    """Decorator to require staff or admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'loggedin' not in session or session.get('role') not in ['admin', 'staff']:
            flash('Staff access required', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def parent_required(f):
    """Decorator to require parent or admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'loggedin' not in session or session.get('role') not in ['admin', 'parent']:
            flash('Parent access required', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# ============================================================
# NOTIFICATION HELPER
# ============================================================

def create_notification(user_id, user_type, title, message):
    """Create a notification for a user"""
    try:
        cursor = get_db_connection()
        cursor.execute(
            "INSERT INTO notifications (user_id, user_type, title, message, status, created_at) VALUES (%s, %s, %s, %s, 'Unread', NOW())",
            (user_id, user_type, title, message)
        )
        mysql.connection.commit()
        cursor.close()
    except Exception as e:
        print(f"Notification error: {e}")

def get_notification_count(user_id, user_type):
    """Get unread notification count"""
    try:
        cursor = get_db_connection()
        cursor.execute(
            "SELECT COUNT(*) as count FROM notifications WHERE user_id = %s AND user_type = %s AND status = 'Unread'",
            (user_id, user_type)
        )
        result = cursor.fetchone()
        cursor.close()
        return result['count'] if result else 0
    except:
        return 0

# ============================================================
# AUTHENTICATION ROUTES
# ============================================================

# 1. Home page - default
@app.route('/')
def index():
    if 'loggedin' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')  


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully', 'info')
    return redirect(url_for('index')) 


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', 'admin')

        cursor = get_db_connection()

        if role == 'admin':
            cursor.execute('SELECT * FROM admin WHERE admin_email = %s', (email,))
            account = cursor.fetchone()
            if account and check_password_hash(account['password'], password):
                session['loggedin'] = True
                session['id'] = account['admin_id']
                session['name'] = account['admin_name']
                session['email'] = account['admin_email']
                session['role'] = 'admin'
                session['profile_image'] = account.get('profile_image', 'admin pic.jpg')
                cursor.close()
                return redirect(url_for('dashboard'))

        elif role == 'staff':
            cursor.execute('SELECT * FROM staff WHERE staff_email = %s AND is_active = TRUE', (email,))
            account = cursor.fetchone()
            if account and check_password_hash(account['password'], password):
                session['loggedin'] = True
                session['id'] = account['staff_id']
                session['name'] = account['staff_name']
                session['email'] = account['staff_email']
                session['role'] = 'staff'
                session['center_id'] = account.get('center_id')
                session['profile_image'] = account.get('profile_image', 'admin pic.jpg')
                cursor.close()
                return redirect(url_for('dashboard'))

        elif role == 'parent':
            cursor.execute('SELECT * FROM parent WHERE parent_email = %s AND is_active = TRUE', (email,))
            account = cursor.fetchone()
            if account and check_password_hash(account['password'], password):
                session['loggedin'] = True
                session['id'] = account['parent_id']
                session['name'] = account['parent_name']
                session['email'] = account['parent_email']
                session['role'] = 'parent'
                session['center_id'] = account.get('center_id')
                session['profile_image'] = account.get('profile_image', 'admin pic.jpg')
                cursor.close()
                return redirect(url_for('dashboard'))

        cursor.close()
        flash('Invalid email or password', 'danger')

    return render_template('login.html')



@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    """Forgot password with OTP"""
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        role = request.form.get('role', 'parent')

        cursor = get_db_connection()
        user = None

        if role == 'admin':
            cursor.execute('SELECT admin_id, admin_name, admin_email FROM admin WHERE admin_email = %s', (email,))
            user = cursor.fetchone()
        elif role == 'staff':
            cursor.execute('SELECT staff_id, staff_name, staff_email FROM staff WHERE staff_email = %s', (email,))
            user = cursor.fetchone()
        elif role == 'parent':
            cursor.execute('SELECT parent_id, parent_name, parent_email FROM parent WHERE parent_email = %s', (email,))
            user = cursor.fetchone()

        cursor.close()

        if user:
            otp = generate_otp()
            session['reset_otp'] = otp
            session['reset_email'] = email
            session['reset_role'] = role
            session['reset_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            try:
                msg = Message('Password Reset OTP - Child Care Management',
                              recipients=[email])
                msg.body = f"""Hello {user.get('admin_name') or user.get('staff_name') or user.get('parent_name')},

Your OTP for password reset is: {otp}

This OTP will expire in 10 minutes.

If you did not request this, please ignore this email.

Best regards,
Child Care Management Team"""
                mail.send(msg)
                flash('OTP has been sent to your email', 'success')
                return redirect(url_for('verify_otp'))
            except Exception as e:
                flash('Failed to send email. Please try again.', 'danger')
                print(f"Email error: {e}")
        else:
            flash('Email not found', 'danger')

    return render_template('forgot_password.html')

@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    """Verify OTP for password reset"""
    if 'reset_otp' not in session:
        flash('Session expired. Please request OTP again.', 'warning')
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':
        entered_otp = request.form.get('otp', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        if entered_otp != session.get('reset_otp'):
            flash('Invalid OTP', 'danger')
            return render_template('verify_otp.html')

        if new_password != confirm_password:
            flash('Passwords do not match', 'danger')
            return render_template('verify_otp.html')

        if len(new_password) < 6:
            flash('Password must be at least 6 characters', 'danger')
            return render_template('verify_otp.html')

        # Update password
        hashed_password = generate_password_hash(new_password)
        cursor = get_db_connection()

        if session.get('reset_role') == 'admin':
            cursor.execute('UPDATE admin SET password = %s WHERE admin_email = %s',
                          (hashed_password, session.get('reset_email')))
        elif session.get('reset_role') == 'staff':
            cursor.execute('UPDATE staff SET password = %s WHERE staff_email = %s',
                          (hashed_password, session.get('reset_email')))
        elif session.get('reset_role') == 'parent':
            cursor.execute('UPDATE parent SET password = %s WHERE parent_email = %s',
                          (hashed_password, session.get('reset_email')))

        mysql.connection.commit()
        cursor.close()

        session.pop('reset_otp', None)
        session.pop('reset_email', None)
        session.pop('reset_role', None)
        session.pop('reset_time', None)

        flash('Password reset successful! Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('verify_otp.html')

# ============================================================
# DASHBOARD ROUTES
# ============================================================

@app.route('/dashboard')
@login_required
def dashboard():
    """Role-based dashboard"""
    role = session.get('role')

    if role == 'admin':
        return redirect(url_for('admin_dashboard'))
    elif role == 'staff':
        return redirect(url_for('staff_dashboard'))
    elif role == 'parent':
        return redirect(url_for('parent_dashboard'))

    return redirect(url_for('login'))

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    """Admin Dashboard"""
    cursor = get_db_connection()

    # Statistics
    cursor.execute('SELECT COUNT(*) as total FROM children WHERE is_active = TRUE')
    total_children = cursor.fetchone()['total']

    cursor.execute('SELECT COUNT(*) as total FROM staff WHERE is_active = TRUE')
    total_staff = cursor.fetchone()['total']

    cursor.execute('SELECT COUNT(*) as total FROM parent WHERE is_active = TRUE')
    total_parents = cursor.fetchone()['total']

    cursor.execute('SELECT COUNT(*) as total FROM centers')
    total_centers = cursor.fetchone()['total']

    # Today's attendance — fallback to latest available date if today has no data
    today = datetime.now().strftime('%Y-%m-%d')
    cursor.execute("SELECT MAX(date) as latest FROM attendance")
    latest_row = cursor.fetchone()
    attendance_date = latest_row['latest'].strftime('%Y-%m-%d') if latest_row and latest_row['latest'] else today

    cursor.execute(
        "SELECT COUNT(*) as present FROM attendance WHERE date = %s AND status IN ('Present', 'Late')",
        (attendance_date,)
    )
    today_present = cursor.fetchone()['present']

    cursor.execute(
        "SELECT COUNT(*) as absent FROM attendance WHERE date = %s AND status = 'Absent'",
        (attendance_date,)
    )
    today_absent = cursor.fetchone()['absent']

    # Revenue — current month
    cursor.execute(
        "SELECT COALESCE(SUM(amount_paid), 0) as revenue FROM fees WHERE fee_month = %s AND fee_year = %s",
        (datetime.now().strftime('%B'), datetime.now().year)
    )
    monthly_revenue = cursor.fetchone()['revenue']

    # If current month has no data, fallback to most recent month
    if monthly_revenue == 0:
        cursor.execute(
            "SELECT COALESCE(SUM(amount_paid), 0) as revenue FROM fees"
        )
        monthly_revenue = cursor.fetchone()['revenue']

    cursor.execute(
        "SELECT COALESCE(SUM(balance_due), 0) as pending FROM fees WHERE status IN ('Pending', 'Overdue', 'Partial')"
    )
    pending_fees = cursor.fetchone()['pending']

    # Total activities count
    cursor.execute("SELECT COUNT(*) as total FROM activities")
    total_activities = cursor.fetchone()['total']

    # Recent activities
    cursor.execute(
        "SELECT a.*, c.child_name, s.staff_name FROM activities a JOIN children c ON a.child_id = c.child_id LEFT JOIN staff s ON a.staff_id = s.staff_id ORDER BY a.activity_date DESC, a.created_at DESC LIMIT 5"
    )
    recent_activities = cursor.fetchall()

    # Pending pickup requests
    cursor.execute(
        "SELECT pr.*, c.child_name, p.parent_name, p.parent_email FROM pickup_requests pr JOIN children c ON pr.child_id = c.child_id JOIN parent p ON c.parent_id = p.parent_id WHERE pr.status = 'Pending' ORDER BY pr.generated_time DESC LIMIT 5"
    )
    pending_pickups = cursor.fetchall()

    # Notifications
    notification_count = get_notification_count(session['id'], 'admin')
    cursor.execute(
        "SELECT * FROM notifications WHERE user_id = %s AND user_type = 'admin' ORDER BY created_at DESC LIMIT 5",
        (session['id'],)
    )
    notifications = cursor.fetchall()

    cursor.close()

    return render_template('dashboard_admin.html',
                         total_children=total_children,
                         total_staff=total_staff,
                         total_parents=total_parents,
                         total_centers=total_centers,
                         today_present=today_present,
                         today_absent=today_absent,
                         monthly_revenue=monthly_revenue,
                         pending_fees=pending_fees,
                         total_activities=total_activities,
                         recent_activities=recent_activities,
                         pending_pickups=pending_pickups,
                         notifications=notifications,
                         notification_count=notification_count)

@app.route('/staff/dashboard')
@staff_required
def staff_dashboard():
    """Staff Dashboard"""
    cursor = get_db_connection()

    today = datetime.now().strftime('%Y-%m-%d')

    # Today's attendance count
    cursor.execute(
        "SELECT COUNT(*) as count FROM attendance WHERE date = %s AND staff_id = %s",
        (today, session['id'])
    )
    today_attendance = cursor.fetchone()['count']

    # Assigned children
    cursor.execute(
        "SELECT COUNT(*) as count FROM children WHERE center_id = %s AND is_active = TRUE",
        (session.get('center_id'),)
    )
    assigned_children = cursor.fetchone()['count']

    # Pending pickups
    cursor.execute(
        "SELECT COUNT(*) as count FROM pickup_requests pr JOIN children c ON pr.child_id = c.child_id WHERE c.center_id = %s AND pr.status = 'Pending'",
        (session.get('center_id'),)
    )
    pending_pickups = cursor.fetchone()['count']

    # Recent activities by this staff
    cursor.execute(
        "SELECT a.*, c.child_name FROM activities a JOIN children c ON a.child_id = c.child_id WHERE a.staff_id = %s ORDER BY a.created_at DESC LIMIT 5",
        (session['id'],)
    )
    recent_activities = cursor.fetchall()

    # Children list
    cursor.execute(
        "SELECT c.*, p.parent_name, p.phone_number FROM children c JOIN parent p ON c.parent_id = p.parent_id WHERE c.center_id = %s AND c.is_active = TRUE",
        (session.get('center_id'),)
    )
    children = cursor.fetchall()

    # Notifications
    notification_count = get_notification_count(session['id'], 'staff')
    cursor.execute(
        "SELECT * FROM notifications WHERE user_id = %s AND user_type = 'staff' ORDER BY created_at DESC LIMIT 5",
        (session['id'],)
    )
    notifications = cursor.fetchall()

    cursor.close()

    return render_template('dashboard_staff.html',
                         today_attendance=today_attendance,
                         assigned_children=assigned_children,
                         pending_pickups=pending_pickups,
                         recent_activities=recent_activities,
                         children=children,
                         notifications=notifications,
                         notification_count=notification_count)

@app.route('/parent/dashboard')
@parent_required
def parent_dashboard():
    """Parent Dashboard"""
    cursor = get_db_connection()

    # Get parent's children
    cursor.execute(
        "SELECT c.*, p.parent_name FROM children c JOIN parent p ON c.parent_id = p.parent_id WHERE c.parent_id = %s AND c.is_active = TRUE",
        (session['id'],)
    )
    children = cursor.fetchall()

    # Fee status - total
    cursor.execute(
        "SELECT COALESCE(SUM(balance_due), 0) as pending FROM fees WHERE parent_id = %s AND status IN ('Pending', 'Overdue', 'Partial')",
        (session['id'],)
    )
    pending_fees = cursor.fetchone()['pending']

    # Fee status - per child (latest pending fee)
    cursor.execute(
        """SELECT f.child_id, c.child_name,
               COALESCE(SUM(f.balance_due), 0) as total_due,
               MAX(f.due_date) as due_date,
               SUM(f.total_amount) as total_amount,
               SUM(f.amount_paid) as amount_paid,
               COUNT(*) as pending_count
           FROM fees f
           JOIN children c ON f.child_id = c.child_id
           WHERE f.parent_id = %s AND f.status IN ('Pending', 'Overdue', 'Partial')
           GROUP BY f.child_id, c.child_name""",
        (session['id'],)
    )
    child_fees = {row['child_id']: row for row in cursor.fetchall()}

    # Recent attendance
    cursor.execute(
        "SELECT a.*, c.child_name FROM attendance a JOIN children c ON a.child_id = c.child_id WHERE c.parent_id = %s ORDER BY a.date DESC LIMIT 5",
        (session['id'],)
    )
    recent_attendance = cursor.fetchall()

    # Recent activities
    cursor.execute(
        "SELECT a.*, c.child_name FROM activities a JOIN children c ON a.child_id = c.child_id WHERE c.parent_id = %s ORDER BY a.activity_date DESC LIMIT 5",
        (session['id'],)
    )
    recent_activities = cursor.fetchall()

    # Notifications
    notification_count = get_notification_count(session['id'], 'parent')
    cursor.execute(
        "SELECT * FROM notifications WHERE user_id = %s AND user_type = 'parent' ORDER BY created_at DESC LIMIT 5",
        (session['id'],)
    )
    notifications = cursor.fetchall()

    cursor.close()

    return render_template('dashboard_parent.html',
                         children=children,
                         pending_fees=pending_fees,
                         child_fees=child_fees,
                         recent_attendance=recent_attendance,
                         recent_activities=recent_activities,
                         notifications=notifications,
                         notification_count=notification_count)


# ============================================================
# USER MANAGEMENT ROUTES (ADMIN)
# ============================================================

@app.route('/admin/staff')
@admin_required
def admin_staff():
    """Manage Staff"""
    cursor = get_db_connection()
    search = request.args.get('search', '')
    center_filter = request.args.get('center', '')
    page = request.args.get('page', 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page

    query = "SELECT s.*, c.center_name FROM staff s LEFT JOIN centers c ON s.center_id = c.center_id WHERE 1=1"
    count_query = "SELECT COUNT(*) as total FROM staff s WHERE 1=1"
    params = []
    count_params = []

    if search:
        query += " AND (s.staff_name LIKE %s OR s.staff_email LIKE %s OR s.phone_number LIKE %s)"
        count_query += " AND (s.staff_name LIKE %s OR s.staff_email LIKE %s OR s.phone_number LIKE %s)"
        like_search = f"%{search}%"
        params.extend([like_search, like_search, like_search])
        count_params.extend([like_search, like_search, like_search])

    if center_filter:
        query += " AND s.center_id = %s"
        count_query += " AND s.center_id = %s"
        params.append(center_filter)
        count_params.append(center_filter)

    query += " ORDER BY s.created_at DESC LIMIT %s OFFSET %s"
    params.extend([per_page, offset])

    cursor.execute(query, tuple(params))
    staff_list = cursor.fetchall()

    cursor.execute(count_query, tuple(count_params))
    total = cursor.fetchone()['total']

    cursor.execute("SELECT center_id, center_name FROM centers")
    centers = cursor.fetchall()

    cursor.close()

    total_pages = (total + per_page - 1) // per_page

    return render_template('admin/staff.html', 
                         staff_list=staff_list, 
                         centers=centers,
                         search=search,
                         center_filter=center_filter,
                         page=page,
                         total_pages=total_pages,
                         total=total)

@app.route('/admin/staff/add', methods=['POST'])
@admin_required
def add_staff():
    """Add new staff"""
    name = request.form.get('staff_name')
    email = request.form.get('staff_email')
    phone = request.form.get('phone_number')
    address = request.form.get('address')
    dob = request.form.get('dob')
    role = request.form.get('role', 'staff')
    gender = request.form.get('gender')
    qualification = request.form.get('qualification')
    joining_date = request.form.get('joining_date')
    aadhar = request.form.get('aadhar_number')
    center_id = request.form.get('center_id')
    password = request.form.get('password', 'staff123')

    cursor = get_db_connection()
    cursor.execute('SELECT staff_id FROM staff WHERE staff_email = %s', (email,))
    if cursor.fetchone():
        cursor.close()
        flash('Email already exists', 'danger')
        return redirect(url_for('admin_staff'))

    hashed_password = generate_password_hash(password)

    profile_image = 'default_staff.png'
    if 'profile_image' in request.files:
        file = request.files['profile_image']
        if file and allowed_file(file.filename):
            filename = secure_filename(f"staff_{email}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], 'profiles', filename))
            profile_image = filename

    cursor.execute(
        """INSERT INTO staff (staff_name, staff_email, phone_number, address, dob, role, gender, 
           qualification, joining_date, aadhar_number, password, center_id, profile_image)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (name, email, phone, address, dob, role, gender, qualification, joining_date, aadhar, 
         hashed_password, center_id, profile_image)
    )
    mysql.connection.commit()
    staff_id = cursor.lastrowid
    cursor.close()

    create_notification(session['id'], 'admin', 'New Staff Added', f'{name} has been added as staff')
    flash('Staff added successfully', 'success')
    return redirect(url_for('admin_staff'))

@app.route('/admin/staff/edit/<int:staff_id>', methods=['POST'])
@admin_required
def edit_staff(staff_id):
    """Edit staff"""
    name = request.form.get('staff_name')
    email = request.form.get('staff_email')
    phone = request.form.get('phone_number')
    address = request.form.get('address')
    dob = request.form.get('dob')
    role = request.form.get('role')
    gender = request.form.get('gender')
    qualification = request.form.get('qualification')
    joining_date = request.form.get('joining_date')
    aadhar = request.form.get('aadhar_number')
    center_id = request.form.get('center_id')
    is_active = request.form.get('is_active') == 'on'

    cursor = get_db_connection()

    profile_image = None
    if 'profile_image' in request.files:
        file = request.files['profile_image']
        if file and allowed_file(file.filename):
            filename = secure_filename(f"staff_{email}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], 'profiles', filename))
            profile_image = filename

    if profile_image:
        cursor.execute(
            """UPDATE staff SET staff_name=%s, staff_email=%s, phone_number=%s, address=%s, dob=%s, 
               role=%s, gender=%s, qualification=%s, joining_date=%s, aadhar_number=%s, 
               center_id=%s, profile_image=%s, is_active=%s WHERE staff_id=%s""",
            (name, email, phone, address, dob, role, gender, qualification, joining_date, aadhar,
             center_id, profile_image, is_active, staff_id)
        )
    else:
        cursor.execute(
            """UPDATE staff SET staff_name=%s, staff_email=%s, phone_number=%s, address=%s, dob=%s, 
               role=%s, gender=%s, qualification=%s, joining_date=%s, aadhar_number=%s, 
               center_id=%s, is_active=%s WHERE staff_id=%s""",
            (name, email, phone, address, dob, role, gender, qualification, joining_date, aadhar,
             center_id, is_active, staff_id)
        )

    mysql.connection.commit()
    cursor.close()

    flash('Staff updated successfully', 'success')
    return redirect(url_for('admin_staff'))

@app.route('/admin/staff/delete/<int:staff_id>')
@admin_required
def delete_staff(staff_id):
    """Delete staff (soft delete)"""
    cursor = get_db_connection()
    cursor.execute('UPDATE staff SET is_active = FALSE WHERE staff_id = %s', (staff_id,))
    mysql.connection.commit()
    cursor.close()
    flash('Staff deactivated successfully', 'success')
    return redirect(url_for('admin_staff'))

@app.route('/admin/parents')
@admin_required
def admin_parents():
    """Manage Parents"""
    cursor = get_db_connection()
    search = request.args.get('search', '')
    center_filter = request.args.get('center', '')
    page = request.args.get('page', 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page

    query = "SELECT p.*, c.center_name FROM parent p LEFT JOIN centers c ON p.center_id = c.center_id WHERE 1=1"
    count_query = "SELECT COUNT(*) as total FROM parent p WHERE 1=1"
    params = []
    count_params = []

    if search:
        query += " AND (p.parent_name LIKE %s OR p.parent_email LIKE %s OR p.phone_number LIKE %s)"
        count_query += " AND (p.parent_name LIKE %s OR p.parent_email LIKE %s OR p.phone_number LIKE %s)"
        like_search = f"%{search}%"
        params.extend([like_search, like_search, like_search])
        count_params.extend([like_search, like_search, like_search])

    if center_filter:
        query += " AND p.center_id = %s"
        count_query += " AND p.center_id = %s"
        params.append(center_filter)
        count_params.append(center_filter)

    query += " ORDER BY p.created_at DESC LIMIT %s OFFSET %s"
    params.extend([per_page, offset])

    cursor.execute(query, tuple(params))
    parents = cursor.fetchall()

    cursor.execute(count_query, tuple(count_params))
    total = cursor.fetchone()['total']

    cursor.execute("SELECT center_id, center_name FROM centers")
    centers = cursor.fetchall()

    cursor.close()

    total_pages = (total + per_page - 1) // per_page

    return render_template('admin/parents.html',
                         parents=parents,
                         centers=centers,
                         search=search,
                         center_filter=center_filter,
                         page=page,
                         total_pages=total_pages,
                         total=total)

@app.route('/admin/parents/add', methods=['POST'])
@admin_required
def add_parent():
    """Add new parent"""
    name = request.form.get('parent_name')
    email = request.form.get('parent_email')
    phone = request.form.get('phone_number')
    address = request.form.get('address')
    pincode = request.form.get('pincode')
    relationship = request.form.get('relationship')
    id_proof = request.form.get('id_proof_number')
    occupation = request.form.get('occupation')
    alternate = request.form.get('alternate_number')
    center_id = request.form.get('center_id')
    password = request.form.get('password', 'parent123')

    cursor = get_db_connection()
    cursor.execute('SELECT parent_id FROM parent WHERE parent_email = %s', (email,))
    if cursor.fetchone():
        cursor.close()
        flash('Email already exists', 'danger')
        return redirect(url_for('admin_parents'))

    hashed_password = generate_password_hash(password)

    profile_image = 'default_parent.png'
    if 'profile_image' in request.files:
        file = request.files['profile_image']
        if file and allowed_file(file.filename):
            filename = secure_filename(f"parent_{email}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], 'profiles', filename))
            profile_image = filename

    cursor.execute(
        """INSERT INTO parent (parent_name, parent_email, phone_number, address, pincode, relationship,
           id_proof_number, occupation, alternate_number, password, center_id, profile_image)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (name, email, phone, address, pincode, relationship, id_proof, occupation, alternate,
         hashed_password, center_id, profile_image)
    )
    mysql.connection.commit()
    cursor.close()

    create_notification(session['id'], 'admin', 'New Parent Added', f'{name} has been added as parent')
    flash('Parent added successfully', 'success')
    return redirect(url_for('admin_parents'))

@app.route('/admin/parents/edit/<int:parent_id>', methods=['POST'])
@admin_required
def edit_parent(parent_id):
    """Edit parent"""
    name = request.form.get('parent_name')
    email = request.form.get('parent_email')
    phone = request.form.get('phone_number')
    address = request.form.get('address')
    pincode = request.form.get('pincode')
    relationship = request.form.get('relationship')
    id_proof = request.form.get('id_proof_number')
    occupation = request.form.get('occupation')
    alternate = request.form.get('alternate_number')
    center_id = request.form.get('center_id')
    is_active = request.form.get('is_active') == 'on'

    cursor = get_db_connection()

    profile_image = None
    if 'profile_image' in request.files:
        file = request.files['profile_image']
        if file and allowed_file(file.filename):
            filename = secure_filename(f"parent_{email}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], 'profiles', filename))
            profile_image = filename

    if profile_image:
        cursor.execute(
            """UPDATE parent SET parent_name=%s, parent_email=%s, phone_number=%s, address=%s, pincode=%s,
               relationship=%s, id_proof_number=%s, occupation=%s, alternate_number=%s, center_id=%s,
               profile_image=%s, is_active=%s WHERE parent_id=%s""",
            (name, email, phone, address, pincode, relationship, id_proof, occupation, alternate,
             center_id, profile_image, is_active, parent_id)
        )
    else:
        cursor.execute(
            """UPDATE parent SET parent_name=%s, parent_email=%s, phone_number=%s, address=%s, pincode=%s,
               relationship=%s, id_proof_number=%s, occupation=%s, alternate_number=%s, center_id=%s,
               is_active=%s WHERE parent_id=%s""",
            (name, email, phone, address, pincode, relationship, id_proof, occupation, alternate,
             center_id, is_active, parent_id)
        )

    mysql.connection.commit()
    cursor.close()

    flash('Parent updated successfully', 'success')
    return redirect(url_for('admin_parents'))

@app.route('/admin/parents/delete/<int:parent_id>')
@admin_required
def delete_parent(parent_id):
    """Delete parent (soft delete)"""
    cursor = get_db_connection()
    cursor.execute('UPDATE parent SET is_active = FALSE WHERE parent_id = %s', (parent_id,))
    mysql.connection.commit()
    cursor.close()
    flash('Parent deactivated successfully', 'success')
    return redirect(url_for('admin_parents'))

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """User profile"""
    if request.method == 'POST':
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')

        if new_password != confirm_password:
            flash('Passwords do not match', 'danger')
            return redirect(url_for('profile'))

        if len(new_password) < 6:
            flash('Password must be at least 6 characters', 'danger')
            return redirect(url_for('profile'))

        cursor = get_db_connection()
        role = session.get('role')
        user_id = session['id']

        # Verify current password
        if role == 'admin':
            cursor.execute('SELECT password FROM admin WHERE admin_id = %s', (user_id,))
        elif role == 'staff':
            cursor.execute('SELECT password FROM staff WHERE staff_id = %s', (user_id,))
        elif role == 'parent':
            cursor.execute('SELECT password FROM parent WHERE parent_id = %s', (user_id,))

        user = cursor.fetchone()
        if not user or not check_password_hash(user['password'], current_password):
            cursor.close()
            flash('Current password is incorrect', 'danger')
            return redirect(url_for('profile'))

        # Update password
        hashed_password = generate_password_hash(new_password)
        if role == 'admin':
            cursor.execute('UPDATE admin SET password = %s WHERE admin_id = %s', (hashed_password, user_id))
        elif role == 'staff':
            cursor.execute('UPDATE staff SET password = %s WHERE staff_id = %s', (hashed_password, user_id))
        elif role == 'parent':
            cursor.execute('UPDATE parent SET password = %s WHERE parent_id = %s', (hashed_password, user_id))

        mysql.connection.commit()
        cursor.close()
        flash('Password updated successfully', 'success')
        return redirect(url_for('profile'))

    return render_template('profile.html')


# ============================================================
# CHILDREN MANAGEMENT ROUTES
# ============================================================

@app.route('/children')
@login_required
def children_list():
    """List all children"""
    cursor = get_db_connection()
    search = request.args.get('search', '')
    center_filter = request.args.get('center', '')
    plan_filter = request.args.get('plan', '')
    page = request.args.get('page', 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page

    # Build query based on role
    if session.get('role') == 'parent':
        base_query = "SELECT c.*, p.parent_name, p.phone_number, p.parent_email, cn.center_name FROM children c JOIN parent p ON c.parent_id = p.parent_id LEFT JOIN centers cn ON c.center_id = cn.center_id WHERE c.parent_id = %s AND c.is_active = TRUE"
        count_query = "SELECT COUNT(*) as total FROM children WHERE parent_id = %s AND is_active = TRUE"
        params = [session['id']]
        count_params = [session['id']]
    else:
        base_query = "SELECT c.*, p.parent_name, p.phone_number, p.parent_email, cn.center_name FROM children c JOIN parent p ON c.parent_id = p.parent_id LEFT JOIN centers cn ON c.center_id = cn.center_id WHERE c.is_active = TRUE"
        count_query = "SELECT COUNT(*) as total FROM children WHERE is_active = TRUE"
        params = []
        count_params = []

        if session.get('role') == 'staff' and session.get('center_id'):
            base_query += " AND c.center_id = %s"
            count_query += " AND center_id = %s"
            params.append(session['center_id'])
            count_params.append(session['center_id'])

    if search:
        base_query += " AND (c.child_name LIKE %s OR p.parent_name LIKE %s OR c.blood_group LIKE %s)"
        count_query += " AND (child_name LIKE %s OR parent_id IN (SELECT parent_id FROM parent WHERE parent_name LIKE %s))"
        like_search = f"%{search}%"
        params.extend([like_search, like_search, like_search])
        count_params.extend([like_search, like_search])

    if center_filter:
        base_query += " AND c.center_id = %s"
        count_query += " AND center_id = %s"
        params.append(center_filter)
        count_params.append(center_filter)

    if plan_filter:
        base_query += " AND c.plan_type = %s"
        count_query += " AND plan_type = %s"
        params.append(plan_filter)
        count_params.append(plan_filter)

    base_query += " ORDER BY c.created_at DESC LIMIT %s OFFSET %s"
    params.extend([per_page, offset])

    cursor.execute(base_query, tuple(params))
    children = cursor.fetchall()

    cursor.execute(count_query, tuple(count_params))
    total = cursor.fetchone()['total']

    cursor.execute("SELECT center_id, center_name FROM centers")
    centers = cursor.fetchall()

    cursor.execute("SELECT DISTINCT plan_type FROM fee_structure")
    plans = cursor.fetchall()

    cursor.close()

    total_pages = (total + per_page - 1) // per_page

    return render_template('children/list.html',
                         children=children,
                         centers=centers,
                         plans=plans,
                         search=search,
                         center_filter=center_filter,
                         plan_filter=plan_filter,
                         page=page,
                         total_pages=total_pages,
                         total=total)

@app.route('/children/add', methods=['GET', 'POST'])
@staff_required
def add_child():
    """Add new child"""
    if request.method == 'POST':
        center_id = request.form.get('center_id')
        child_name = request.form.get('child_name')
        dob = request.form.get('dob')
        gender = request.form.get('gender')
        blood_group = request.form.get('blood_group')
        allergies = request.form.get('allergies')
        medical_notes = request.form.get('medical_notes')
        emergency_contact = request.form.get('emergency_contact')
        parent_id = request.form.get('parent_id')
        admission_date = request.form.get('admission_date')
        plan_type = request.form.get('plan_type')

        photo = 'default_child.png'
        if 'photo' in request.files:
            file = request.files['photo']
        if file and allowed_file(file.filename):
            filename = secure_filename(f"child_{child_name.replace(' ', '_')}_{file.filename}")
            children_folder = os.path.join(app.config['UPLOAD_FOLDER'], 'children')
            os.makedirs(children_folder, exist_ok=True)  # ← folder இல்லையென்றால் உருவாக்கும்
            file.save(os.path.join(children_folder, filename))
            photo = filename

        cursor = get_db_connection()
        cursor.execute(
            """INSERT INTO children (center_id, child_name, dob, gender, blood_group, allergies, 
               medical_notes, emergency_contact, parent_id, admission_date, plan_type, photo)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (center_id, child_name, dob, gender, blood_group, allergies, medical_notes,
             emergency_contact, parent_id, admission_date, plan_type, photo)
        )
        mysql.connection.commit()
        child_id = cursor.lastrowid
        cursor.close()

        # Create notification for parent
        create_notification(parent_id, 'parent', 'Child Registered', 
                          f'{child_name} has been registered successfully')

        flash('Child registered successfully', 'success')
        return redirect(url_for('children_list'))

    cursor = get_db_connection()
    cursor.execute("SELECT center_id, center_name FROM centers")
    centers = cursor.fetchall()

    cursor.execute("SELECT parent_id, parent_name FROM parent WHERE is_active = TRUE")
    parents = cursor.fetchall()

    cursor.execute("SELECT plan_type FROM fee_structure")
    plans = cursor.fetchall()

    cursor.close()

    return render_template('children/add.html', centers=centers, parents=parents, plans=plans)

@app.route('/children/edit/<int:child_id>', methods=['GET', 'POST'])
@staff_required
def edit_child(child_id):
    """Edit child"""
    cursor = get_db_connection()

    if request.method == 'POST':
        center_id = request.form.get('center_id')
        child_name = request.form.get('child_name')
        dob = request.form.get('dob')
        gender = request.form.get('gender')
        blood_group = request.form.get('blood_group')
        allergies = request.form.get('allergies')
        medical_notes = request.form.get('medical_notes')
        emergency_contact = request.form.get('emergency_contact')
        parent_id = request.form.get('parent_id')
        plan_type = request.form.get('plan_type')
        is_active = request.form.get('is_active') == 'on'

        photo = None
        if 'photo' in request.files:
            file = request.files['photo']
            if file and allowed_file(file.filename):
                filename = secure_filename(f"child_{child_name.replace(' ', '_')}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], 'children', filename))
                photo = filename

        if photo:
            cursor.execute(
                """UPDATE children SET center_id=%s, child_name=%s, dob=%s, gender=%s, blood_group=%s,
                   allergies=%s, medical_notes=%s, emergency_contact=%s, parent_id=%s, plan_type=%s,
                   photo=%s, is_active=%s WHERE child_id=%s""",
                (center_id, child_name, dob, gender, blood_group, allergies, medical_notes,
                 emergency_contact, parent_id, plan_type, photo, is_active, child_id)
            )
        else:
            cursor.execute(
                """UPDATE children SET center_id=%s, child_name=%s, dob=%s, gender=%s, blood_group=%s,
                   allergies=%s, medical_notes=%s, emergency_contact=%s, parent_id=%s, plan_type=%s,
                   is_active=%s WHERE child_id=%s""",
                (center_id, child_name, dob, gender, blood_group, allergies, medical_notes,
                 emergency_contact, parent_id, plan_type, is_active, child_id)
            )

        mysql.connection.commit()
        cursor.close()
        flash('Child updated successfully', 'success')
        return redirect(url_for('children_list'))

    cursor.execute(
        "SELECT c.*, p.parent_name FROM children c JOIN parent p ON c.parent_id = p.parent_id WHERE c.child_id = %s",
        (child_id,)
    )
    child = cursor.fetchone()

    cursor.execute("SELECT center_id, center_name FROM centers")
    centers = cursor.fetchall()

    cursor.execute("SELECT parent_id, parent_name FROM parent WHERE is_active = TRUE")
    parents = cursor.fetchall()

    cursor.execute("SELECT plan_type FROM fee_structure")
    plans = cursor.fetchall()

    cursor.close()

    return render_template('children/edit.html', child=child, centers=centers, parents=parents, plans=plans)

@app.route('/children/view/<int:child_id>')
@login_required
def view_child(child_id):
    """View child details"""
    cursor = get_db_connection()

    # Check access permissions
    if session.get('role') == 'parent':
        cursor.execute("SELECT parent_id FROM children WHERE child_id = %s", (child_id,))
        child = cursor.fetchone()
        if not child or child['parent_id'] != session['id']:
            cursor.close()
            flash('Access denied', 'danger')
            return redirect(url_for('children_list'))

    cursor.execute(
        """SELECT c.*, p.parent_name, p.phone_number, p.parent_email, p.address, p.alternate_number,
           cn.center_name, cn.location
           FROM children c 
           JOIN parent p ON c.parent_id = p.parent_id 
           LEFT JOIN centers cn ON c.center_id = cn.center_id 
           WHERE c.child_id = %s""",
        (child_id,)
    )
    child = cursor.fetchone()

    # Attendance history
    cursor.execute(
        "SELECT * FROM attendance WHERE child_id = %s ORDER BY date DESC LIMIT 30",
        (child_id,)
    )
    attendance = cursor.fetchall()

    # Activities
    cursor.execute(
        "SELECT a.*, s.staff_name FROM activities a LEFT JOIN staff s ON a.staff_id = s.staff_id WHERE a.child_id = %s ORDER BY a.activity_date DESC LIMIT 10",
        (child_id,)
    )
    activities = cursor.fetchall()

    # Fees
    cursor.execute(
        "SELECT * FROM fees WHERE child_id = %s ORDER BY fee_year DESC, fee_month DESC",
        (child_id,)
    )
    fees = cursor.fetchall()

    cursor.close()

    return render_template('children/view.html', child=child, attendance=attendance, activities=activities, fees=fees)

@app.route('/children/delete/<int:child_id>')
@admin_required
def delete_child(child_id):
    """Delete child (soft delete)"""
    cursor = get_db_connection()
    cursor.execute('UPDATE children SET is_active = FALSE WHERE child_id = %s', (child_id,))
    mysql.connection.commit()
    cursor.close()
    flash('Child deactivated successfully', 'success')
    return redirect(url_for('children_list'))

# ============================================================
# ATTENDANCE MANAGEMENT ROUTES
# ============================================================

@app.route('/attendance')
@login_required
def attendance_list():
    """Attendance list"""
    cursor = get_db_connection()
    # Default to latest date that has data instead of today
    cursor.execute("SELECT MAX(date) as latest FROM attendance")
    _latest_row = cursor.fetchone()
    _default_date = _latest_row['latest'].strftime('%Y-%m-%d') if _latest_row and _latest_row['latest'] else datetime.now().strftime('%Y-%m-%d')
    date_filter = request.args.get('date', _default_date)
    center_filter = request.args.get('center', '')
    status_filter = request.args.get('status', '')
    page = request.args.get('page', 1, type=int)
    per_page = 15
    offset = (page - 1) * per_page

    query = """SELECT a.*, c.child_name, c.photo, p.parent_name, s.staff_name 
               FROM attendance a 
               JOIN children c ON a.child_id = c.child_id 
               JOIN parent p ON c.parent_id = p.parent_id 
               LEFT JOIN staff s ON a.staff_id = s.staff_id 
               WHERE a.date = %s"""
    count_query = "SELECT COUNT(*) as total FROM attendance WHERE date = %s"
    params = [date_filter]
    count_params = [date_filter]

    if session.get('role') == 'parent':
        query += " AND c.parent_id = %s"
        count_query += " AND child_id IN (SELECT child_id FROM children WHERE parent_id = %s)"
        params.append(session['id'])
        count_params.append(session['id'])
    elif session.get('role') == 'staff' and session.get('center_id'):
        query += " AND c.center_id = %s"
        count_query += " AND child_id IN (SELECT child_id FROM children WHERE center_id = %s)"
        params.append(session['center_id'])
        count_params.append(session['center_id'])

    if center_filter:
        query += " AND c.center_id = %s"
        count_query += " AND child_id IN (SELECT child_id FROM children WHERE center_id = %s)"
        params.append(center_filter)
        count_params.append(center_filter)

    if status_filter:
        query += " AND a.status = %s"
        count_query += " AND status = %s"
        params.append(status_filter)
        count_params.append(status_filter)

    query += " ORDER BY a.check_in_time DESC LIMIT %s OFFSET %s"
    params.extend([per_page, offset])

    cursor.execute(query, tuple(params))
    attendance = cursor.fetchall()

    cursor.execute(count_query, tuple(count_params))
    total = cursor.fetchone()['total']

    cursor.execute("SELECT center_id, center_name FROM centers")
    centers = cursor.fetchall()

    # Attendance summary
    cursor.execute(
        "SELECT status, COUNT(*) as count FROM attendance WHERE date = %s GROUP BY status",
        (date_filter,)
    )
    summary = cursor.fetchall()

    cursor.close()

    total_pages = (total + per_page - 1) // per_page

    return render_template('attendance/list.html',
                         attendance=attendance,
                         centers=centers,
                         date_filter=date_filter,
                         center_filter=center_filter,
                         status_filter=status_filter,
                         summary=summary,
                         page=page,
                         total_pages=total_pages,
                         total=total)

@app.route('/attendance/mark', methods=['GET', 'POST'])
@staff_required
def mark_attendance():
    """Mark attendance"""
    cursor = get_db_connection()
    today = datetime.now().strftime('%Y-%m-%d')

    if request.method == 'POST':
        child_id = request.form.get('child_id')
        status = request.form.get('status')
        check_in = request.form.get('check_in')
        check_out = request.form.get('check_out')
        notes = request.form.get('notes')

        # Check if already marked
        cursor.execute(
            "SELECT attendance_id FROM attendance WHERE child_id = %s AND date = %s",
            (child_id, today)
        )
        existing = cursor.fetchone()

        if existing:
            cursor.execute(
                """UPDATE attendance SET status=%s, check_in_time=%s, check_out_time=%s, 
                   notes=%s, staff_id=%s WHERE attendance_id=%s""",
                (status, check_in, check_out, notes, session['id'], existing['attendance_id'])
            )
        else:
            cursor.execute(
                """INSERT INTO attendance (child_id, staff_id, date, check_in_time, check_out_time, status, notes)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (child_id, session['id'], today, check_in, check_out, status, notes)
            )

        mysql.connection.commit()

        # Get child and parent info for notification
        cursor.execute(
            """SELECT c.child_name, c.parent_id, p.parent_name, p.parent_email 
               FROM children c JOIN parent p ON c.parent_id = p.parent_id 
               WHERE c.child_id = %s""",
            (child_id,)
        )
        child = cursor.fetchone()

        if child:
            if status == 'Absent':
                create_notification(child['parent_id'], 'parent', 'Attendance Alert',
                                  f"{child['child_name']} was marked absent today")
            else:
                create_notification(child['parent_id'], 'parent', 'Attendance Marked',
                                  f"{child['child_name']} was marked {status} today")

            # Send email to parent
            if child.get('parent_email'):
                try:
                    status_emoji = '✅' if status == 'Present' else '❌' if status == 'Absent' else '⚠️'
                    msg = Message(
                        f'Attendance Update - {child["child_name"]} | {today}',
                        recipients=[child['parent_email']]
                    )
                    msg.body = f"""Dear {child['parent_name']},

This is to inform you that today's attendance for your child has been recorded.

Child Name  : {child['child_name']}
Date        : {today}
Status      : {status_emoji} {status}
Check-in    : {check_in if check_in else 'N/A'}
Check-out   : {check_out if check_out else 'N/A'}
Notes       : {notes if notes else 'None'}

If you have any questions, please contact the center.

Best regards,
Child Care Management Team"""
                    mail.send(msg)
                except Exception as e:
                    print(f"Attendance email error: {e}")

        cursor.close()
        flash('Attendance marked successfully', 'success')
        return redirect(url_for('mark_attendance'))

    # Get children for this staff's center
    if session.get('center_id'):
        cursor.execute(
            """SELECT c.*, p.parent_name FROM children c 
               JOIN parent p ON c.parent_id = p.parent_id 
               WHERE c.center_id = %s AND c.is_active = TRUE 
               AND c.child_id NOT IN (SELECT child_id FROM attendance WHERE date = %s)""",
            (session['center_id'], today)
        )
    else:
        cursor.execute(
            """SELECT c.*, p.parent_name FROM children c 
               JOIN parent p ON c.parent_id = p.parent_id 
               WHERE c.is_active = TRUE 
               AND c.child_id NOT IN (SELECT child_id FROM attendance WHERE date = %s)""",
            (today,)
        )

    children = cursor.fetchall()

    # Already marked today
    cursor.execute(
        """SELECT a.*, c.child_name FROM attendance a 
           JOIN children c ON a.child_id = c.child_id 
           WHERE a.date = %s AND a.staff_id = %s""",
        (today, session['id'])
    )
    marked_today = cursor.fetchall()

    cursor.close()

    return render_template('attendance/mark.html', children=children, marked_today=marked_today, today=today)

@app.route('/attendance/report')
@login_required
def attendance_report():
    """Attendance report"""
    cursor = get_db_connection()
    month = request.args.get('month', datetime.now().month)
    year = request.args.get('year', datetime.now().year)
    child_id = request.args.get('child_id', '')

    query = """SELECT a.*, c.child_name FROM attendance a 
               JOIN children c ON a.child_id = c.child_id 
               WHERE MONTH(a.date) = %s AND YEAR(a.date) = %s"""
    params = [month, year]

    if session.get('role') == 'parent':
        query += " AND c.parent_id = %s"
        params.append(session['id'])
    elif child_id:
        query += " AND a.child_id = %s"
        params.append(child_id)

    query += " ORDER BY a.date DESC"

    cursor.execute(query, tuple(params))
    attendance = cursor.fetchall()

    # Summary
    cursor.execute(
        """SELECT status, COUNT(*) as count FROM attendance a 
           JOIN children c ON a.child_id = c.child_id 
           WHERE MONTH(a.date) = %s AND YEAR(a.date) = %s""",
        (month, year)
    )
    summary = cursor.fetchall()

    cursor.execute("SELECT child_id, child_name FROM children WHERE is_active = TRUE")
    children = cursor.fetchall()

    cursor.close()

    return render_template('attendance/report.html',
                         attendance=attendance,
                         summary=summary,
                         children=children,
                         month=month,
                         year=year,
                         child_id=child_id)

@app.route('/attendance/export-pdf')
@login_required
def export_attendance_pdf():
    """Export attendance to PDF"""
    cursor = get_db_connection()
    month = request.args.get('month', datetime.now().month)
    year = request.args.get('year', datetime.now().year)

    cursor.execute(
        """SELECT a.*, c.child_name, s.staff_name FROM attendance a 
           JOIN children c ON a.child_id = c.child_id 
           LEFT JOIN staff s ON a.staff_id = s.staff_id 
           WHERE MONTH(a.date) = %s AND YEAR(a.date) = %s 
           ORDER BY a.date DESC""",
        (month, year)
    )
    attendance = cursor.fetchall()
    cursor.close()

    # Generate PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], fontSize=18, textColor=colors.HexColor('#4e73df'), spaceAfter=20, alignment=TA_CENTER)

    elements.append(Paragraph("Attendance Report", title_style))
    elements.append(Paragraph(f"Month: {month}/{year}", styles['Normal']))
    elements.append(Spacer(1, 20))

    data = [['Date', 'Child Name', 'Status', 'Check In', 'Check Out', 'Staff']]
    for row in attendance:
        data.append([
            str(row['date']),
            row['child_name'],
            row['status'],
            str(row['check_in_time']) if row['check_in_time'] else '-',
            str(row['check_out_time']) if row['check_out_time'] else '-',
            row['staff_name'] if row['staff_name'] else '-'
        ])

    table = Table(data, colWidths=[1.2*inch, 1.5*inch, 1*inch, 1*inch, 1*inch, 1.2*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4e73df')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))

    elements.append(table)
    doc.build(elements)

    buffer.seek(0)
    return send_file(buffer, mimetype='application/pdf', as_attachment=True, download_name=f'attendance_report_{month}_{year}.pdf')


# ============================================================
# ACTIVITIES MANAGEMENT ROUTES
# ============================================================

@app.route('/activities')
@login_required
def activities_list():
    """List activities"""
    cursor = get_db_connection()
    # Default to latest date that has activity data
    cursor.execute("SELECT MAX(activity_date) as latest FROM activities")
    _latest_row = cursor.fetchone()
    _default_date = _latest_row['latest'].strftime('%Y-%m-%d') if _latest_row and _latest_row['latest'] else datetime.now().strftime('%Y-%m-%d')
    date_filter = request.args.get('date', _default_date)
    child_id = request.args.get('child_id', '')
    page = request.args.get('page', 1, type=int)
    per_page = 15
    offset = (page - 1) * per_page

    query = """SELECT a.*, c.child_name, c.photo, s.staff_name 
               FROM activities a 
               JOIN children c ON a.child_id = c.child_id 
               LEFT JOIN staff s ON a.staff_id = s.staff_id 
               WHERE a.activity_date = %s"""
    count_query = "SELECT COUNT(*) as total FROM activities WHERE activity_date = %s"
    params = [date_filter]
    count_params = [date_filter]

    if session.get('role') == 'parent':
        query += " AND c.parent_id = %s"
        count_query += " AND child_id IN (SELECT child_id FROM children WHERE parent_id = %s)"
        params.append(session['id'])
        count_params.append(session['id'])
    elif child_id:
        query += " AND a.child_id = %s"
        count_query += " AND child_id = %s"
        params.append(child_id)
        count_params.append(child_id)
    elif session.get('role') == 'staff' and session.get('center_id'):
        query += " AND c.center_id = %s"
        count_query += " AND child_id IN (SELECT child_id FROM children WHERE center_id = %s)"
        params.append(session['center_id'])
        count_params.append(session['center_id'])

    query += " ORDER BY a.created_at DESC LIMIT %s OFFSET %s"
    params.extend([per_page, offset])

    cursor.execute(query, tuple(params))
    activities = cursor.fetchall()

    cursor.execute(count_query, tuple(count_params))
    total = cursor.fetchone()['total']

    cursor.execute("SELECT child_id, child_name FROM children WHERE is_active = TRUE")
    children = cursor.fetchall()

    cursor.close()

    total_pages = (total + per_page - 1) // per_page

    return render_template('activities/list.html',
                         activities=activities,
                         children=children,
                         date_filter=date_filter,
                         child_id=child_id,
                         page=page,
                         total_pages=total_pages,
                         total=total)

@app.route('/activities/add', methods=['GET', 'POST'])
@staff_required
def add_activity():
    """Add activity"""
    if request.method == 'POST':
        child_id = request.form.get('child_id')
        activity_date = request.form.get('activity_date')
        meal_plan = request.form.get('meal_plan')
        sleep_time = request.form.get('sleep_time')
        play_time = request.form.get('play_time')
        learning_notes = request.form.get('learning_notes')
        exercise_notes = request.form.get('exercise_notes')
        health_notes = request.form.get('health_notes')
        extra_notes = request.form.get('extra_notes')

        cursor = get_db_connection()
        cursor.execute(
            """INSERT INTO activities (child_id, staff_id, activity_date, meal_plan, sleep_time, play_time,
               learning_notes, exercise_notes, health_notes, extra_notes)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (child_id, session['id'], activity_date, meal_plan, sleep_time, play_time,
             learning_notes, exercise_notes, health_notes, extra_notes)
        )
        mysql.connection.commit()

        # Notify parent
        cursor.execute("SELECT parent_id, child_name FROM children WHERE child_id = %s", (child_id,))
        child = cursor.fetchone()
        if child:
            create_notification(child['parent_id'], 'parent', 'Daily Activity Update',
                              f"Activity log updated for {child['child_name']}")

        cursor.close()
        flash('Activity added successfully', 'success')
        return redirect(url_for('activities_list'))

    cursor = get_db_connection()
    if session.get('center_id'):
        cursor.execute(
            "SELECT child_id, child_name FROM children WHERE center_id = %s AND is_active = TRUE",
            (session['center_id'],)
        )
    else:
        cursor.execute("SELECT child_id, child_name FROM children WHERE is_active = TRUE")
    children = cursor.fetchall()
    cursor.close()

    return render_template('activities/add.html', children=children)

@app.route('/activities/edit/<int:activity_id>', methods=['GET', 'POST'])
@staff_required
def edit_activity(activity_id):
    """Edit activity"""
    cursor = get_db_connection()

    if request.method == 'POST':
        meal_plan = request.form.get('meal_plan')
        sleep_time = request.form.get('sleep_time')
        play_time = request.form.get('play_time')
        learning_notes = request.form.get('learning_notes')
        exercise_notes = request.form.get('exercise_notes')
        health_notes = request.form.get('health_notes')
        extra_notes = request.form.get('extra_notes')

        cursor.execute(
            """UPDATE activities SET meal_plan=%s, sleep_time=%s, play_time=%s, learning_notes=%s,
               exercise_notes=%s, health_notes=%s, extra_notes=%s WHERE activity_id=%s""",
            (meal_plan, sleep_time, play_time, learning_notes, exercise_notes, health_notes, extra_notes, activity_id)
        )
        mysql.connection.commit()
        cursor.close()
        flash('Activity updated successfully', 'success')
        return redirect(url_for('activities_list'))

    cursor.execute(
        """SELECT a.*, c.child_name FROM activities a 
           JOIN children c ON a.child_id = c.child_id WHERE a.activity_id = %s""",
        (activity_id,)
    )
    activity = cursor.fetchone()
    cursor.close()

    return render_template('activities/edit.html', activity=activity)

@app.route('/activities/view/<int:activity_id>')
@login_required
def view_activity(activity_id):
    """View activity details"""
    cursor = get_db_connection()
    cursor.execute(
        """SELECT a.*, c.child_name, c.photo, s.staff_name 
           FROM activities a 
           JOIN children c ON a.child_id = c.child_id 
           LEFT JOIN staff s ON a.staff_id = s.staff_id 
           WHERE a.activity_id = %s""",
        (activity_id,)
    )
    activity = cursor.fetchone()
    cursor.close()

    if not activity:
        flash('Activity not found', 'danger')
        return redirect(url_for('activities_list'))

    return render_template('activities/view.html', activity=activity)

# ============================================================
# FEE MANAGEMENT ROUTES
# ============================================================

@app.route('/fees')
@login_required
def fees_list():
    """List fees"""
    cursor = get_db_connection()
    status_filter = request.args.get('status', '')
    month_filter = request.args.get('month', '')
    child_id = request.args.get('child_id', '')
    page = request.args.get('page', 1, type=int)
    per_page = 15
    offset = (page - 1) * per_page

    query = """SELECT f.*, c.child_name, p.parent_name, p.parent_email 
               FROM fees f 
               JOIN children c ON f.child_id = c.child_id 
               JOIN parent p ON f.parent_id = p.parent_id 
               WHERE 1=1"""
    count_query = "SELECT COUNT(*) as total FROM fees WHERE 1=1"
    params = []
    count_params = []

    if session.get('role') == 'parent':
        query += " AND f.parent_id = %s"
        count_query += " AND parent_id = %s"
        params.append(session['id'])
        count_params.append(session['id'])

    if status_filter:
        query += " AND f.status = %s"
        count_query += " AND status = %s"
        params.append(status_filter)
        count_params.append(status_filter)

    if month_filter:
        query += " AND f.fee_month = %s"
        count_query += " AND fee_month = %s"
        params.append(month_filter)
        count_params.append(month_filter)

    if child_id:
        query += " AND f.child_id = %s"
        count_query += " AND child_id = %s"
        params.append(child_id)
        count_params.append(child_id)

    query += " ORDER BY f.created_at DESC LIMIT %s OFFSET %s"
    params.extend([per_page, offset])

    cursor.execute(query, tuple(params))
    fees = cursor.fetchall()

    cursor.execute(count_query, tuple(count_params))
    total = cursor.fetchone()['total']

    # Summary
    cursor.execute(
        "SELECT status, COUNT(*) as count, COALESCE(SUM(balance_due), 0) as amount FROM fees GROUP BY status"
    )
    summary = cursor.fetchall()

    cursor.execute("SELECT child_id, child_name FROM children WHERE is_active = TRUE")
    children = cursor.fetchall()

    cursor.close()

    total_pages = (total + per_page - 1) // per_page
    start_page = max(1, page - 2)
    end_page = min(total_pages + 1, page + 3)

    return render_template('fees/list.html',
                         fees=fees,
                         summary=summary,
                         children=children,
                         status_filter=status_filter,
                         month_filter=month_filter,
                         child_id=child_id,
                         start_page=start_page,
                         end_page=end_page,
                         page=page,
                         total_pages=total_pages,
                         total=total)

@app.route('/fees/add', methods=['GET', 'POST'])
@admin_required
def add_fee():
    """Add fee record"""
    if request.method == 'POST':
        child_id = request.form.get('child_id')
        fee_month = request.form.get('fee_month')
        fee_year = request.form.get('fee_year')
        basic_fees = float(request.form.get('basic_fees', 0))
        other_charges = float(request.form.get('other_charges', 0))
        total_amount = basic_fees + other_charges
        due_date = request.form.get('due_date')

        cursor = get_db_connection()
        cursor.execute(
            """SELECT c.child_id, c.child_name, c.parent_id, p.parent_name, p.parent_email 
               FROM children c JOIN parent p ON c.parent_id = p.parent_id 
               WHERE c.child_id = %s""",
            (child_id,)
        )
        child = cursor.fetchone()

        if not child:
            cursor.close()
            flash('Child not found', 'danger')
            return redirect(url_for('add_fee'))

        cursor.execute(
            """INSERT INTO fees (child_id, parent_id, fee_month, fee_year, basic_fees, other_charges,
               total_amount, amount_paid, balance_due, due_date, status)
               VALUES (%s, %s, %s, %s, %s, %s, %s, 0, %s, %s, 'Pending')""",
            (child_id, child['parent_id'], fee_month, fee_year, basic_fees, other_charges,
             total_amount, total_amount, due_date)
        )
        mysql.connection.commit()

        create_notification(child['parent_id'], 'parent', 'New Fee Generated',
                          f"Fee of ₹{total_amount} generated for {fee_month} {fee_year}")

        # Send fee due email to parent
        if child.get('parent_email'):
            try:
                msg = Message(
                    f'Fee Due Notice - {child["child_name"]} | {fee_month} {fee_year}',
                    recipients=[child['parent_email']]
                )
                msg.body = f"""Dear {child['parent_name']},

A new fee has been generated for your child. Please find the details below:

Child Name    : {child['child_name']}
Fee Month     : {fee_month} {fee_year}
Basic Fees    : ₹{basic_fees:.2f}
Other Charges : ₹{other_charges:.2f}
Total Amount  : ₹{total_amount:.2f}
Due Date      : {due_date}
Status        : ⚠️ Pending

Please make the payment before the due date to avoid any inconvenience.

Best regards,
Child Care Management Team"""
                mail.send(msg)
            except Exception as e:
                print(f"Fee email error: {e}")

        cursor.close()
        flash('Fee record added successfully', 'success')
        return redirect(url_for('fees_list'))

    cursor = get_db_connection()
    cursor.execute(
        """SELECT c.child_id, c.child_name, c.plan_type, p.parent_name, p.parent_email
           FROM children c JOIN parent p ON c.parent_id = p.parent_id
           WHERE c.is_active = TRUE ORDER BY c.child_name"""
    )
    children = cursor.fetchall()

    # Fee structure for each plan - for auto-fill
    cursor.execute("SELECT plan_type, monthly_fee, transport_fee FROM fee_structure")
    fee_structures = {row['plan_type']: row for row in cursor.fetchall()}
    cursor.close()

    return render_template('fees/add.html', children=children, fee_structures=fee_structures)

@app.route('/fees/pay/<int:fee_id>', methods=['GET', 'POST'])
@login_required
def pay_fee(fee_id):
    """Pay fee"""
    cursor = get_db_connection()
 
    cursor.execute(
        """SELECT f.*, c.child_name FROM fees f 
           JOIN children c ON f.child_id = c.child_id WHERE f.fee_id = %s""",
        (fee_id,)
    )
    fee = cursor.fetchone()
 
    if not fee:
        cursor.close()
        flash('Fee record not found', 'danger')
        return redirect(url_for('fees_list'))
 
    if session.get('role') == 'parent' and fee['parent_id'] != session['id']:
        cursor.close()
        flash('Access denied', 'danger')
        return redirect(url_for('fees_list'))
 
    if request.method == 'POST':
        # FIXED: Convert to Decimal instead of float
        amount = Decimal(str(request.form.get('amount', 0)))
        payment_method = request.form.get('payment_method', 'Cash')
        transaction_id = request.form.get('transaction_id', '')
 
        if amount <= 0 or amount > fee['balance_due']:
            cursor.close()
            flash('Invalid payment amount', 'danger')
            return redirect(url_for('pay_fee', fee_id=fee_id))
 
        # Now both are Decimal, so this works!
        new_paid = fee['amount_paid'] + amount
        new_balance = fee['total_amount'] - new_paid
 
        if new_balance <= 0:
            status = 'Paid'
        elif new_paid > 0:
            status = 'Partial'
        else:
            status = 'Pending'
 
        receipt_id = generate_receipt_id()
 
        cursor.execute(
            """UPDATE fees SET amount_paid = %s, balance_due = %s, status = %s WHERE fee_id = %s""",
            (new_paid, new_balance, status, fee_id)
        )
 
        cursor.execute(
            """INSERT INTO payments (receipt_id, fee_id, child_id, parent_id, transaction_id, amount, payment_method)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (receipt_id, fee_id, fee['child_id'], fee['parent_id'], transaction_id, amount, payment_method)
        )
 
        mysql.connection.commit()
 
        create_notification(fee['parent_id'], 'parent', 'Payment Received',
                          f"Payment of ₹{amount} received for {fee['child_name']}. Receipt: {receipt_id}")
 
        cursor.close()
        flash(f'Payment successful! Receipt ID: {receipt_id}', 'success')
        return redirect(url_for('fees_list'))
 
    cursor.close()
    return render_template('fees/pay.html', fee=fee)

@app.route('/fees/receipt/<receipt_id>')
@login_required
def view_receipt(receipt_id):
    """View payment receipt"""
    cursor = get_db_connection()
    cursor.execute(
        """SELECT p.*, f.fee_month, f.fee_year, c.child_name, pa.parent_name 
           FROM payments p 
           JOIN fees f ON p.fee_id = f.fee_id 
           JOIN children c ON p.child_id = c.child_id 
           JOIN parent pa ON p.parent_id = pa.parent_id 
           WHERE p.receipt_id = %s""",
        (receipt_id,)
    )
    payment = cursor.fetchone()
    cursor.close()

    if not payment:
        flash('Receipt not found', 'danger')
        return redirect(url_for('fees_list'))

    return render_template('fees/receipt.html', payment=payment)

@app.route('/fees/export-pdf')
@login_required
def export_fees_pdf():
    """Export fees to premium colorful vibrant PDF with all badge styles"""
    cursor = get_db_connection()
    cursor.execute(
        """SELECT f.*, c.child_name, p.parent_name, p.parent_email, p.phone_number, 
                  DATEDIFF(f.due_date, CURDATE()) as days_overdue
           FROM fees f 
           JOIN children c ON f.child_id = c.child_id 
           JOIN parent p ON f.parent_id = p.parent_id 
           ORDER BY f.status DESC, f.fee_month DESC, f.fee_year DESC"""
    )
    fees = cursor.fetchall()
    cursor.close()

    # Calculate summary statistics
    total_collected = sum(float(f['amount_paid'] or 0) for f in fees)
    total_outstanding = sum(float(f['balance_due'] or 0) for f in fees)
    total_amount = total_collected + total_outstanding
    collection_rate = (total_collected / total_amount * 100) if total_amount > 0 else 0
    
    paid_count = sum(1 for f in fees if f['status'] == 'Paid')
    pending_count = sum(1 for f in fees if f['status'] == 'Pending')
    partial_count = sum(1 for f in fees if f['status'] == 'Partial')
    overdue_count = sum(1 for f in fees if f['status'] == 'Overdue')

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=0.5*inch, bottomMargin=0.5*inch, leftMargin=0.5*inch, rightMargin=0.5*inch)
    elements = []
    styles = getSampleStyleSheet()
    
    # ============================================================
    # PREMIUM HEADER WITH VIBRANT GRADIENT
    # ============================================================
    
    # Title with premium styling
    title_style = ParagraphStyle(
        'PremiumTitle',
        parent=styles['Heading1'],
        fontSize=26,
        textColor=colors.HexColor('#667eea'),
        spaceAfter=5,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    subtitle_style = ParagraphStyle(
        'PremiumSubtitle',
        parent=styles['Normal'],
        fontSize=12,
        textColor=colors.HexColor('#764ba2'),
        spaceAfter=25,
        alignment=TA_CENTER,
        fontName='Helvetica-Oblique'
    )
    
    elements.append(Paragraph("💎 FEES REPORT 💎", title_style))
    elements.append(Paragraph("Child Care Management System - Professional Payment Tracking", subtitle_style))
    
    # ============================================================
    # PREMIUM SUMMARY STATISTICS BOX
    # ============================================================
    
    summary_data = [
        ['💰 Total Collected', f'₹{total_collected:,.2f}', f'✓ {paid_count} Paid'],
        ['⚠️ Outstanding', f'₹{total_outstanding:,.2f}', f'⏱ {pending_count} Pending'],
        ['📊 Collection Rate', f'{collection_rate:.1f}%', f'⚬ {partial_count} Partial'],
        ['📋 Total Records', f'{len(fees)} Fees', f'! {overdue_count} Overdue']
    ]
    
    summary_table = Table(summary_data, colWidths=[2*inch, 2*inch, 2*inch])
    summary_table.setStyle(TableStyle([
        # Vibrant gradient background
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f0f4ff')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#667eea')),
        ('TEXTCOLOR', (0, 1), (-1, 1), colors.HexColor('#C62828')),
        ('TEXTCOLOR', (0, 2), (-1, 2), colors.HexColor('#F57C00')),
        ('TEXTCOLOR', (0, 3), (-1, 3), colors.HexColor('#1976D2')),
        
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('PADDING', (0, 0), (-1, -1), 12),
        
        # Alternating colorful row backgrounds
        ('ROWBACKGROUNDS', (0, 0), (-1, 0), [colors.HexColor('#e8ecff')]),
        ('ROWBACKGROUNDS', (0, 1), (-1, 1), [colors.HexColor('#ffebee')]),
        ('ROWBACKGROUNDS', (0, 2), (-1, 2), [colors.HexColor('#fff3e0')]),
        ('ROWBACKGROUNDS', (0, 3), (-1, 3), [colors.HexColor('#e3f2fd')]),
        
        ('BORDER', (0, 0), (-1, -1), 1, colors.HexColor('#bbb')),
        ('ROUNDEDCORNERS', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 15),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 15),
    ]))
    
    elements.append(summary_table)
    elements.append(Spacer(1, 25))

    # ============================================================
    # MAIN FEE RECORDS TABLE WITH COLORFUL BADGES
    # ============================================================
    
    section_title_style = ParagraphStyle(
        'SectionTitle',
        parent=styles['Normal'],
        fontSize=13,
        textColor=colors.HexColor('#764ba2'),
        fontName='Helvetica-Bold',
        spaceAfter=12,
        alignment=TA_LEFT
    )
    elements.append(Paragraph("📊 FEE RECORDS WITH PAYMENT DETAILS", section_title_style))

    # Create detailed colorful table
    data = [['Child', 'Parent', 'Period', 'Total Fee', 'Paid', 'Balance', 'Due Date', 'Status Details']]
    
    for row in fees:
        # Status with all badge styles
        if row['status'] == 'Paid':
            status_display = '✓ PAID\n(Completed)'
            status_color = colors.HexColor('#2E7D32')
        elif row['status'] == 'Partial':
            status_display = '⚬ PARTIAL\n(Installment)'
            status_color = colors.HexColor('#E65100')
        elif row['status'] == 'Overdue':
            status_display = '! OVERDUE\n(⚠️ URGENT)'
            status_color = colors.HexColor('#B71C1C')
        else:  # Pending
            status_display = '⏱ PENDING\n(Due Soon)'
            status_color = colors.HexColor('#C2185B')
        
        # Format amounts with colors
        data.append([
            row['child_name'][:18],
            row['parent_name'][:16],
            f"{row['fee_month'][:3]} {row['fee_year']}",
            f"₹{float(row['total_amount']):.2f}",
            f"₹{float(row['amount_paid'] or 0):.2f}",
            f"₹{float(row['balance_due'] or 0):.2f}",
            row['due_date'].strftime('%d %b %Y') if row['due_date'] else 'N/A',
            status_display
        ])

    # Create table with vibrant styling
    col_widths = [1.0*inch, 0.95*inch, 0.85*inch, 0.95*inch, 0.95*inch, 0.95*inch, 1.0*inch, 1.0*inch]
    table = Table(data, colWidths=col_widths)
    
    table.setStyle(TableStyle([
        # ============= PREMIUM HEADER STYLING =============
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('VALIGN', (0, 0), (-1, 0), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('TOPPADDING', (0, 0), (-1, 0), 14),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 14),
        
        # ============= ROW STYLING =============
        ('ALIGN', (0, 1), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 1), (-1, -1), 'MIDDLE'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('PADDING', (0, 1), (-1, -1), 11),
        
        # ============= ALTERNATING COLORFUL ROWS =============
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [
            colors.HexColor('#ffffff'),
            colors.HexColor('#f8f9ff')
        ]),
        
        # ============= STATUS COLUMN SPECIAL STYLING =============
        ('BACKGROUND', (7, 1), (7, -1), colors.HexColor('#f0e6ff')),
        ('TEXTCOLOR', (7, 1), (7, -1), colors.HexColor('#764ba2')),
        ('FONTNAME', (7, 1), (7, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (7, 1), (7, -1), 9),
        
        # ============= AMOUNT COLUMNS STYLING =============
        # Total Fee - Blue
        ('TEXTCOLOR', (3, 1), (3, -1), colors.HexColor('#667eea')),
        ('FONTNAME', (3, 1), (3, -1), 'Helvetica-Bold'),
        
        # Paid Amount - Green
        ('TEXTCOLOR', (4, 1), (4, -1), colors.HexColor('#2E7D32')),
        ('FONTNAME', (4, 1), (4, -1), 'Helvetica-Bold'),
        
        # Balance - Red
        ('TEXTCOLOR', (5, 1), (5, -1), colors.HexColor('#C62828')),
        ('FONTNAME', (5, 1), (5, -1), 'Helvetica-Bold'),
        
        # ============= BORDERS & LINES =============
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#ddd')),
        ('LINEABOVE', (0, 0), (-1, 0), 2, colors.HexColor('#667eea')),
        ('LINEBELOW', (0, -1), (-1, -1), 2, colors.HexColor('#764ba2')),
        
        # ============= SPECIAL EFFECTS =============
        ('TOPPADDING', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))

    elements.append(table)
    elements.append(Spacer(1, 25))

    # ============================================================
    # COLORFUL STATUS LEGEND
    # ============================================================
    
    legend_title = ParagraphStyle(
        'LegendTitle',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.HexColor('#667eea'),
        fontName='Helvetica-Bold',
        spaceAfter=10
    )
    elements.append(Paragraph("📌 STATUS LEGEND & DEFINITIONS", legend_title))
    
    legend_data = [
        ['✓ PAID', '✅ Full amount received - Payment complete'],
        ['⚬ PARTIAL', '⚡ Some amount received - Balance pending'],
        ['⏱ PENDING', '⌛ No payment yet - Within due date'],
        ['! OVERDUE', '⚠️  No payment - Past due date (ACTION NEEDED)']
    ]
    
    legend_table = Table(legend_data, colWidths=[1.5*inch, 4.5*inch])
    legend_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), colors.HexColor('#E8F5E9')),
        ('BACKGROUND', (0, 1), (0, 1), colors.HexColor('#FFF3E0')),
        ('BACKGROUND', (0, 2), (0, 2), colors.HexColor('#FCE4EC')),
        ('BACKGROUND', (0, 3), (0, 3), colors.HexColor('#FFEBEE')),
        
        ('TEXTCOLOR', (0, 0), (0, 0), colors.HexColor('#2E7D32')),
        ('TEXTCOLOR', (0, 1), (0, 1), colors.HexColor('#E65100')),
        ('TEXTCOLOR', (0, 2), (0, 2), colors.HexColor('#C2185B')),
        ('TEXTCOLOR', (0, 3), (0, 3), colors.HexColor('#B71C1C')),
        
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('PADDING', (0, 0), (-1, -1), 10),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BORDER', (0, 0), (-1, -1), 0.5, colors.HexColor('#ccc')),
    ]))
    elements.append(legend_table)
    elements.append(Spacer(1, 20))

    # ============================================================
    # COLORFUL FOOTER
    # ============================================================
    
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#999'),
        alignment=TA_CENTER,
        spaceAfter=5
    )
    
    elements.append(Spacer(1, 10))
    elements.append(Paragraph(
        f"📅 Generated on {datetime.now().strftime('%d %B %Y at %I:%M %p')} | Collection Rate: {collection_rate:.1f}%",
        footer_style
    ))
    elements.append(Paragraph(
        "🏢 Child Care Management System | Professional Financial Report",
        footer_style
    ))
    elements.append(Paragraph(
        "✨ For confidential use - Please review with parents for feedback",
        footer_style
    ))

    doc.build(elements)
    buffer.seek(0)
    return send_file(
        buffer, 
        mimetype='application/pdf', 
        as_attachment=True, 
        download_name=f'fees_report_premium_{datetime.now().strftime("%d_%b_%Y")}.pdf'
    )

# ============================================================
# PICKUP MANAGEMENT ROUTES
# ============================================================

@app.route('/pickup')
@login_required
def pickup_list():
    """List pickup requests"""
    cursor = get_db_connection()
    status_filter = request.args.get('status', '')
    page = request.args.get('page', 1, type=int)
    per_page = 15
    offset = (page - 1) * per_page

    query = """SELECT pr.*, c.child_name, c.photo, p.parent_name, p.parent_email, p.phone_number, s.staff_name as verified_by_name
               FROM pickup_requests pr 
               JOIN children c ON pr.child_id = c.child_id 
               JOIN parent p ON c.parent_id = p.parent_id 
               LEFT JOIN staff s ON pr.verified_by = s.staff_id 
               WHERE 1=1"""
    count_query = "SELECT COUNT(*) as total FROM pickup_requests WHERE 1=1"
    params = []
    count_params = []

    if session.get('role') == 'parent':
        query += " AND c.parent_id = %s"
        count_query += " AND child_id IN (SELECT child_id FROM children WHERE parent_id = %s)"
        params.append(session['id'])
        count_params.append(session['id'])
    elif session.get('role') == 'staff' and session.get('center_id'):
        query += " AND c.center_id = %s"
        count_query += " AND child_id IN (SELECT child_id FROM children WHERE center_id = %s)"
        params.append(session['center_id'])
        count_params.append(session['center_id'])

    if status_filter:
        query += " AND pr.status = %s"
        count_query += " AND status = %s"
        params.append(status_filter)
        count_params.append(status_filter)

    query += " ORDER BY pr.generated_time DESC LIMIT %s OFFSET %s"
    params.extend([per_page, offset])

    cursor.execute(query, tuple(params))
    pickups = cursor.fetchall()

    cursor.execute(count_query, tuple(count_params))
    total = cursor.fetchone()['total']

    cursor.close()

    total_pages = (total + per_page - 1) // per_page

    return render_template('pickup/list.html',
                         pickups=pickups,
                         status_filter=status_filter,
                         page=page,
                         total_pages=total_pages,
                         total=total)

@app.route('/pickup/generate/<int:child_id>', methods=['GET', 'POST'])
@staff_required
def generate_pickup_otp(child_id):
    """Generate pickup OTP"""
    otp = generate_otp()
    expiry_time = datetime.now() + timedelta(minutes=15)

    cursor = get_db_connection()
    cursor.execute(
        """INSERT INTO pickup_requests (child_id, otp_code, expiry_time, status)
           VALUES (%s, %s, %s, 'Pending')""",
        (child_id, otp, expiry_time)
    )
    mysql.connection.commit()
    pickup_id = cursor.lastrowid

    # Get parent email
    cursor.execute(
        "SELECT p.parent_email, p.parent_name, c.child_name FROM children c JOIN parent p ON c.parent_id = p.parent_id WHERE c.child_id = %s",
        (child_id,)
    )
    parent = cursor.fetchone()
    cursor.close()

    if parent:
        try:
            msg = Message('Child Pickup OTP - Child Care Management',
                          recipients=[parent['parent_email']])
            msg.body = f"""Dear {parent['parent_name']},

An OTP has been generated for picking up your child {parent['child_name']}.

OTP: {otp}
This OTP will expire at {expiry_time.strftime('%I:%M %p')}.

Please share this OTP with the staff member for verification.

Best regards,
Child Care Management Team"""
            mail.send(msg)
            flash(f'OTP sent to {parent["parent_email"]}', 'success')
        except Exception as e:
            flash(f'OTP generated but email failed: {otp}', 'warning')
            print(f"Email error: {e}")

    return redirect(url_for('pickup_list'))

@app.route('/pickup/verify/<int:pickup_id>', methods=['POST'])
@staff_required
def verify_pickup(pickup_id):
    """Verify pickup OTP"""
    entered_otp = request.form.get('otp', '')

    cursor = get_db_connection()
    cursor.execute(
        "SELECT * FROM pickup_requests WHERE pickup_id = %s",
        (pickup_id,)
    )
    pickup = cursor.fetchone()

    if not pickup:
        cursor.close()
        flash('Pickup request not found', 'danger')
        return redirect(url_for('pickup_list'))

    if pickup['status'] != 'Pending':
        cursor.close()
        flash('This pickup request is no longer pending', 'warning')
        return redirect(url_for('pickup_list'))

    if datetime.now() > pickup['expiry_time']:
        cursor.execute(
            "UPDATE pickup_requests SET status = 'Expired' WHERE pickup_id = %s",
            (pickup_id,)
        )
        mysql.connection.commit()
        cursor.close()
        flash('OTP has expired', 'danger')
        return redirect(url_for('pickup_list'))

    if entered_otp != pickup['otp_code']:
        cursor.close()
        flash('Invalid OTP', 'danger')
        return redirect(url_for('pickup_list'))

    # OTP verified
    cursor.execute(
        """UPDATE pickup_requests SET verified = TRUE, verified_by = %s, 
           pickup_time = NOW(), status = 'Verified' WHERE pickup_id = %s""",
        (session['id'], pickup_id)
    )

    cursor.execute(
        """INSERT INTO pickup_logs (pickup_id, child_id, verified_staff, pickup_status, log_time, notes)
           VALUES (%s, %s, %s, 'Successful Pickup', NOW(), 'OTP verified successfully')""",
        (pickup_id, pickup['child_id'], session['id'])
    )

    mysql.connection.commit()

    # Notify parent
    cursor.execute(
        "SELECT parent_id, child_name FROM children WHERE child_id = %s",
        (pickup['child_id'],)
    )
    child = cursor.fetchone()
    if child:
        create_notification(child['parent_id'], 'parent', 'Child Pickup Verified',
                          f"{child['child_name']} has been picked up successfully")

    cursor.close()
    flash('Pickup verified successfully! Child can be released.', 'success')
    return redirect(url_for('pickup_list'))

@app.route('/pickup/logs')
@staff_required
def pickup_logs():
    """View pickup logs"""
    cursor = get_db_connection()
    cursor.execute(
        """SELECT pl.*, c.child_name, s.staff_name, pr.otp_code 
           FROM pickup_logs pl 
           JOIN children c ON pl.child_id = c.child_id 
           LEFT JOIN staff s ON pl.verified_staff = s.staff_id 
           JOIN pickup_requests pr ON pl.pickup_id = pr.pickup_id 
           ORDER BY pl.log_time DESC LIMIT 50"""
    )
    logs = cursor.fetchall()
    cursor.close()

    return render_template('pickup/logs.html', logs=logs)


# ============================================================
# NOTIFICATION ROUTES
# ============================================================

@app.route('/notifications')
@login_required
def notifications_list():
    """List notifications"""
    cursor = get_db_connection()
    cursor.execute(
        "SELECT * FROM notifications WHERE user_id = %s AND user_type = %s ORDER BY created_at DESC",
        (session['id'], session['role'])
    )
    notifications = cursor.fetchall()

    # Mark all as read
    cursor.execute(
        "UPDATE notifications SET status = 'Read' WHERE user_id = %s AND user_type = %s AND status = 'Unread'",
        (session['id'], session['role'])
    )
    mysql.connection.commit()
    cursor.close()

    return render_template('notifications/list.html', notifications=notifications)

@app.route('/notifications/count')
@login_required
def notification_count():
    """Get notification count (AJAX)"""
    count = get_notification_count(session['id'], session['role'])
    return jsonify({'count': count})

@app.route('/notifications/delete/<int:notification_id>')
@login_required
def delete_notification(notification_id):
    """Delete notification"""
    cursor = get_db_connection()
    cursor.execute(
        "DELETE FROM notifications WHERE notification_id = %s AND user_id = %s AND user_type = %s",
        (notification_id, session['id'], session['role'])
    )
    mysql.connection.commit()
    cursor.close()
    flash('Notification deleted', 'success')
    return redirect(url_for('notifications_list'))

# ============================================================
# REPORT ROUTES
# ============================================================

@app.route('/reports')
@admin_required
def reports_dashboard():
    """Reports dashboard"""
    cursor = get_db_connection()

    # Monthly revenue chart data
    cursor.execute(
        """SELECT fee_month, fee_year, SUM(amount_paid) as revenue 
           FROM fees GROUP BY fee_year, fee_month ORDER BY fee_year DESC, 
           FIELD(fee_month, 'January','February','March','April','May','June',
           'July','August','September','October','November','December')"""
    )
    revenue_data = cursor.fetchall()

    # Attendance stats
    cursor.execute(
        """SELECT status, COUNT(*) as count FROM attendance 
           WHERE MONTH(date) = MONTH(CURDATE()) AND YEAR(date) = YEAR(CURDATE()) 
           GROUP BY status"""
    )
    attendance_stats = cursor.fetchall()

    # Center-wise children count
    cursor.execute(
        """SELECT c.center_name, COUNT(ch.child_id) as count 
           FROM centers c LEFT JOIN children ch ON c.center_id = ch.center_id AND ch.is_active = TRUE 
           GROUP BY c.center_id"""
    )
    center_stats = cursor.fetchall()

    cursor.close()

    return render_template('reports/dashboard.html',
                         revenue_data=revenue_data,
                         attendance_stats=attendance_stats,
                         center_stats=center_stats)

@app.route('/reports/children-pdf')
@admin_required
def export_children_pdf():
    """Export children report to PDF"""
    cursor = get_db_connection()
    cursor.execute(
        """SELECT c.*, p.parent_name, p.phone_number, cn.center_name 
           FROM children c 
           JOIN parent p ON c.parent_id = p.parent_id 
           LEFT JOIN centers cn ON c.center_id = cn.center_id 
           WHERE c.is_active = TRUE ORDER BY c.created_at DESC"""
    )
    children = cursor.fetchall()
    cursor.close()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], fontSize=18, textColor=colors.HexColor('#4e73df'), spaceAfter=20, alignment=TA_CENTER)

    elements.append(Paragraph("Children Report", title_style))
    elements.append(Spacer(1, 20))

    data = [['Name', 'DOB', 'Gender', 'Blood Group', 'Parent', 'Center', 'Plan']]
    for row in children:
        data.append([
            row['child_name'],
            str(row['dob']),
            row['gender'],
            row['blood_group'] or '-',
            row['parent_name'],
            row['center_name'] or '-',
            row['plan_type']
        ])

    table = Table(data, colWidths=[1.3*inch, 0.9*inch, 0.7*inch, 0.8*inch, 1.2*inch, 1.1*inch, 1.1*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4e73df')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))

    elements.append(table)
    doc.build(elements)

    buffer.seek(0)
    return send_file(buffer, mimetype='application/pdf', as_attachment=True, download_name='children_report.pdf')

# ============================================================
# CENTER MANAGEMENT ROUTES
# ============================================================

@app.route('/admin/centers')
@admin_required
def admin_centers():
    """Manage centers"""
    cursor = get_db_connection()
    cursor.execute("SELECT * FROM centers")
    centers = cursor.fetchall()

    # Get children count per center
    cursor.execute(
        """SELECT center_id, COUNT(*) as count FROM children WHERE is_active = TRUE GROUP BY center_id"""
    )
    child_counts = {row['center_id']: row['count'] for row in cursor.fetchall()}

    cursor.close()
    return render_template('admin/centers.html', centers=centers, child_counts=child_counts)

@app.route('/admin/centers/add', methods=['POST'])
@admin_required
def add_center():
    """Add new center"""
    center_id = request.form.get('center_id')
    center_name = request.form.get('center_name')
    location = request.form.get('location')
    contact = request.form.get('contact_number')
    email = request.form.get('email')
    capacity = request.form.get('capacity')
    manager = request.form.get('manager_name')

    cursor = get_db_connection()
    cursor.execute(
        """INSERT INTO centers (center_id, center_name, location, contact_number, email, capacity, manager_name)
           VALUES (%s, %s, %s, %s, %s, %s, %s)""",
        (center_id, center_name, location, contact, email, capacity, manager)
    )
    mysql.connection.commit()
    cursor.close()

    flash('Center added successfully', 'success')
    return redirect(url_for('admin_centers'))

# ============================================================
# API ROUTES (AJAX)
# ============================================================

@app.route('/api/children/<int:parent_id>')
@login_required
def api_children_by_parent(parent_id):
    """Get children by parent ID"""
    cursor = get_db_connection()
    cursor.execute(
        "SELECT child_id, child_name FROM children WHERE parent_id = %s AND is_active = TRUE",
        (parent_id,)
    )
    children = cursor.fetchall()
    cursor.close()
    return jsonify(children)

@app.route('/api/fee-structure/<plan_type>')
@login_required
def api_fee_structure(plan_type):
    """Get fee structure by plan type"""
    cursor = get_db_connection()
    cursor.execute(
        "SELECT * FROM fee_structure WHERE plan_type = %s",
        (plan_type,)
    )
    structure = cursor.fetchone()
    cursor.close()
    return jsonify(structure)

@app.route('/api/attendance-stats')
@admin_required
def api_attendance_stats():
    """Get attendance stats for charts"""
    cursor = get_db_connection()
    today = datetime.now().strftime('%Y-%m-%d')

    # Last 7 days attendance
    stats = []
    for i in range(6, -1, -1):
        date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
        cursor.execute(
            "SELECT COUNT(*) as present FROM attendance WHERE date = %s AND status IN ('Present', 'Late')",
            (date,)
        )
        present = cursor.fetchone()['present']
        cursor.execute(
            "SELECT COUNT(*) as absent FROM attendance WHERE date = %s AND status = 'Absent'",
            (date,)
        )
        absent = cursor.fetchone()['absent']
        stats.append({'date': date, 'present': present, 'absent': absent})

    cursor.close()
    return jsonify(stats)


# ============================================================
# REGISTRATION ROUTES (Self-registration for Staff & Parent)
# ============================================================

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Self-registration page for staff and parent"""
    if 'loggedin' in session:
        return redirect(url_for('dashboard'))

    cursor = get_db_connection()
    cursor.execute('SELECT center_id, center_name, location, capacity FROM centers ORDER BY center_name')
    centers = cursor.fetchall()
    cursor.close()

    if request.method == 'POST':
        role = request.form.get('role_type')  # 'staff' or 'parent'
        if role == 'staff':
            return redirect(url_for('register_staff'))
        else:
            return redirect(url_for('register_parent'))

    return render_template('register.html', centers=centers)


@app.route('/register/staff', methods=['POST'])
def register_staff():
    """Process staff self-registration"""
    name        = request.form.get('staff_name', '').strip()
    email       = request.form.get('staff_email', '').strip()
    phone       = request.form.get('phone_number', '').strip()
    address     = request.form.get('address', '').strip()
    dob         = request.form.get('dob') or None
    role        = request.form.get('role', 'staff')
    gender      = request.form.get('gender')
    qual        = request.form.get('qualification', '').strip()
    joining     = request.form.get('joining_date') or None
    aadhar      = request.form.get('aadhar_number', '').strip()
    center_id   = request.form.get('center_id')
    password    = request.form.get('password', '')
    confirm_pw  = request.form.get('confirm_password', '')

    cursor = get_db_connection()
    cursor.execute('SELECT center_id, center_name, location, capacity FROM centers ORDER BY center_name')
    centers = cursor.fetchall()

    if not all([name, email, phone, center_id, password]):
        cursor.close()
        flash('Please fill all required fields.', 'danger')
        return render_template('register.html', centers=centers, active_tab='staff')

    if password != confirm_pw:
        cursor.close()
        flash('Passwords do not match.', 'danger')
        return render_template('register.html', centers=centers, active_tab='staff')

    cursor.execute('SELECT staff_id FROM staff WHERE staff_email = %s', (email,))
    if cursor.fetchone():
        cursor.close()
        flash('An account with this email already exists.', 'danger')
        return render_template('register.html', centers=centers, active_tab='staff')

    hashed_pw = generate_password_hash(password)

    profile_image = 'default_staff.png'
    if 'profile_image' in request.files:
        file = request.files['profile_image']
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(f"staff_{email}_{file.filename}")
            os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'profiles'), exist_ok=True)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], 'profiles', filename))
            profile_image = filename

    cursor.execute(
        """INSERT INTO staff (staff_name, staff_email, phone_number, address, dob, role, gender,
           qualification, joining_date, aadhar_number, password, center_id, profile_image)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (name, email, phone, address, dob, role, gender, qual, joining, aadhar,
         hashed_pw, center_id, profile_image)
    )
    mysql.connection.commit()
    cursor.close()

    flash(f'Welcome {name}! Your staff account has been created. Please login.', 'success')
    return redirect(url_for('login'))


@app.route('/register/parent', methods=['POST'])
def register_parent():
    """Process parent self-registration"""
    name        = request.form.get('parent_name', '').strip()
    email       = request.form.get('parent_email', '').strip()
    phone       = request.form.get('phone_number', '').strip()
    address     = request.form.get('address', '').strip()
    pincode     = request.form.get('pincode', '').strip()
    relationship = request.form.get('relationship', '')
    id_proof    = request.form.get('id_proof_number', '').strip()
    occupation  = request.form.get('occupation', '').strip()
    alternate   = request.form.get('alternate_number', '').strip()
    center_id   = request.form.get('center_id')
    password    = request.form.get('password', '')
    confirm_pw  = request.form.get('confirm_password', '')

    cursor = get_db_connection()
    cursor.execute('SELECT center_id, center_name, location, capacity FROM centers ORDER BY center_name')
    centers = cursor.fetchall()

    if not all([name, email, phone, address, center_id, password]):
        cursor.close()
        flash('Please fill all required fields.', 'danger')
        return render_template('register.html', centers=centers, active_tab='parent')

    if password != confirm_pw:
        cursor.close()
        flash('Passwords do not match.', 'danger')
        return render_template('register.html', centers=centers, active_tab='parent')

    cursor.execute('SELECT parent_id FROM parent WHERE parent_email = %s', (email,))
    if cursor.fetchone():
        cursor.close()
        flash('An account with this email already exists.', 'danger')
        return render_template('register.html', centers=centers, active_tab='parent')

    hashed_pw = generate_password_hash(password)

    profile_image = 'default_parent.png'
    if 'profile_image' in request.files:
        file = request.files['profile_image']
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(f"parent_{email}_{file.filename}")
            os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'profiles'), exist_ok=True)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], 'profiles', filename))
            profile_image = filename

    cursor.execute(
        """INSERT INTO parent (parent_name, parent_email, phone_number, address, pincode, relationship,
           id_proof_number, occupation, alternate_number, password, center_id, profile_image)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (name, email, phone, address, pincode, relationship, id_proof, occupation, alternate,
         hashed_pw, center_id, profile_image)
    )
    mysql.connection.commit()
    cursor.close()

    flash(f'Welcome {name}! Your parent account has been created. Please login.', 'success')
    return redirect(url_for('login'))

# ============================================================
# ERROR HANDLERS
# ============================================================

@app.errorhandler(404)
def not_found(error):
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('errors/500.html'), 500

# ============================================================
# CONTEXT PROCESSORS
# ============================================================

@app.context_processor
def inject_globals():
    """Inject global variables into templates"""
    notification_count = 0
    if 'loggedin' in session:
        notification_count = get_notification_count(session.get('id', 0), session.get('role', ''))
    return dict(notification_count=notification_count, now=datetime.now())

@app.route('/admin/reports/download/children-parents', methods=['GET'])
@admin_required
def download_children_parents_report():
    try:
        cursor = get_db_connection()
        pdf_file = generate_children_with_parents_report(cursor)
        cursor.close()
        pdf_file.seek(0)
        return send_file(pdf_file, mimetype='application/pdf', as_attachment=True,
            download_name=f'Children_Parents_Report_{datetime.now().strftime("%d_%m_%Y_%H_%M_%S")}.pdf')
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('dashboard'))


@app.route('/admin/reports/download/fees-payment', methods=['GET'])
@admin_required
def download_fees_payment_report():
    try:
        cursor = get_db_connection()
        pdf_file = generate_fees_payment_report(cursor)
        cursor.close()
        pdf_file.seek(0)
        return send_file(pdf_file, mimetype='application/pdf', as_attachment=True,
            download_name=f'Fees_Payment_Report_{datetime.now().strftime("%d_%m_%Y_%H_%M_%S")}.pdf')
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('dashboard'))


@app.route('/admin/reports/download/parents-children', methods=['GET'])
@admin_required
def download_parents_children_report():
    try:
        cursor = get_db_connection()
        pdf_file = generate_parent_children_report(cursor)
        cursor.close()
        pdf_file.seek(0)
        return send_file(pdf_file, mimetype='application/pdf', as_attachment=True,
            download_name=f'Parents_Children_Report_{datetime.now().strftime("%d_%m_%Y_%H_%M_%S")}.pdf')
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('dashboard'))


@app.route('/admin/reports/download/staff-children', methods=['GET'])
@admin_required
def download_staff_children_report():
    try:
        cursor = get_db_connection()
        pdf_file = generate_staff_children_report(cursor)
        cursor.close()
        pdf_file.seek(0)
        return send_file(pdf_file, mimetype='application/pdf', as_attachment=True,
            download_name=f'Staff_Children_Report_{datetime.now().strftime("%d_%m_%Y_%H_%M_%S")}.pdf')
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('dashboard'))
@app.route('/admin/reports/download/staff', methods=['GET'])
@admin_required
def download_staff_report():
    try:
        cursor = get_db_connection()
        pdf_file = generate_staff_report(cursor)
        cursor.close()
        pdf_file.seek(0)
        return send_file(
            pdf_file,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'Staff_Report_{datetime.now().strftime("%d_%m_%Y_%H_%M_%S")}.pdf'
        )
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('dashboard'))
# ============================================================
# MAIN
# ============================================================



if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)