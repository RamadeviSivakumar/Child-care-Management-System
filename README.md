<<<<<<< HEAD
# Child Care Management System

A complete full-stack web application for managing child care centers digitally with secure parent/staff/admin operations.

## Features

### Authentication & Security
- Secure login with role-based access control (Admin, Staff, Parent)
- Password hashing using Werkzeug Security
- Session management with timeout handling
- Forgot password with email OTP verification
- CSRF protection and SQL injection prevention

### Modules
1. **User Management** - Admin can manage Staff and Parent accounts
2. **Child Registration** - Register children with photos, medical notes, and emergency contacts
3. **Attendance Management** - Daily attendance marking with check-in/check-out
4. **Daily Activities** - Track meals, sleep, play, learning, exercise, and health
5. **Fee Management** - Generate fees, track payments, generate receipts
6. **Pickup Verification** - OTP-based secure child pickup system
7. **Notifications** - Real-time alerts for attendance, fees, and activities
8. **Reports** - PDF export and analytics dashboards with Chart.js

## Technology Stack

- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5, Font Awesome, Chart.js
- **Backend**: Python Flask
- **Database**: MySQL
- **PDF Generation**: ReportLab
- **Email**: Flask-Mail

## Installation

### Prerequisites
- Python 3.8+
- MySQL Server
- pip

### Step 1: Clone/Download the Project
```bash
cd childcare_management
```

### Step 2: Create Virtual Environment (Recommended)
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Setup MySQL Database
```bash
# Login to MySQL
mysql -u root -p

# Create database and import schema
source database.sql
```

Or use:
```bash
mysql -u root -p < database.sql
```

### Step 5: Configure Application
Edit `app.py` and update the following configurations:

```python
# MySQL Configuration
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'your_mysql_password'  # Change this
app.config['MYSQL_DB'] = 'childcare_db'

# Mail Configuration (for OTP)
app.config['MAIL_USERNAME'] = 'your-email@gmail.com'  # Change this
app.config['MAIL_PASSWORD'] = 'your-app-password'     # Change this
```

### Step 6: Run the Application
```bash
python app.py
```

The application will be available at: `http://localhost:5000`

## Default Login Credentials

| Role  | Email                    | Password   |
|-------|--------------------------|------------|
| Admin | admin@childcare.com      | admin123   |
| Staff | anitha@childcare.com     | staff123   |
| Staff | rajesh@childcare.com     | staff123   |
| Staff | meena@childcare.com      | staff123   |
| Staff | suresh@childcare.com     | staff123   |
| Parent| venkatesh@email.com      | parent123  |
| Parent| lakshmi@email.com        | parent123  |
| Parent| karthik@email.com        | parent123  |
| Parent| priya@email.com          | parent123  |
| Parent| rahul@email.com          | parent123  |

## Project Structure

```
childcare_management/
├── app.py                          # Main Flask application
├── requirements.txt                # Python dependencies
├── database.sql                    # MySQL database schema & sample data
├── README.md                       # This file
├── static/
│   ├── css/
│   │   └── style.css              # Custom stylesheet
│   ├── js/
│   │   └── script.js              # Custom JavaScript
│   ├── uploads/
│   │   ├── children/              # Child photos
│   │   ├── profiles/              # User profile photos
│   │   └── reports/               # Generated reports
│   └── images/                    # Static images
└── templates/
    ├── base.html                   # Base template
    ├── login.html                  # Login page
    ├── forgot_password.html        # Forgot password
    ├── verify_otp.html             # OTP verification
    ├── dashboard_admin.html        # Admin dashboard
    ├── dashboard_staff.html        # Staff dashboard
    ├── dashboard_parent.html       # Parent dashboard
    ├── profile.html                # User profile
    ├── admin/
    │   ├── staff.html              # Manage staff
    │   ├── parents.html            # Manage parents
    │   └── centers.html            # Manage centers
    ├── children/
    │   ├── list.html               # Children list
    │   ├── add.html                # Add child
    │   ├── edit.html               # Edit child
    │   └── view.html               # View child profile
    ├── attendance/
    │   ├── list.html               # Attendance list
    │   ├── mark.html               # Mark attendance
    │   └── report.html             # Attendance report
    ├── activities/
    │   ├── list.html               # Activities list
    │   ├── add.html                # Add activity
    │   ├── edit.html               # Edit activity
    │   └── view.html               # View activity
    ├── fees/
    │   ├── list.html               # Fees list
    │   ├── add.html                # Add fee
    │   ├── pay.html                # Pay fee
    │   └── receipt.html            # Payment receipt
    ├── pickup/
    │   ├── list.html               # Pickup requests
    │   └── logs.html               # Pickup logs
    ├── notifications/
    │   └── list.html               # Notifications
    ├── reports/
    │   └── dashboard.html          # Reports dashboard
    └── errors/
        ├── 404.html                # 404 error page
        └── 500.html                # 500 error page
```

## Key Features Explained

### 1. Role-Based Access Control
- **Admin**: Full access to all features, user management, reports
- **Staff**: Attendance marking, activity updates, pickup verification
- **Parent**: View child's profile, attendance, activities, fees, and pay online

### 2. OTP-Based Pickup Verification
1. Staff clicks "Generate OTP" for a child
2. System generates 6-digit OTP and emails it to parent
3. Parent shares OTP with pickup person
4. Staff enters OTP to verify and release child
5. Pickup is logged for audit trail

### 3. Fee Management
- Automatic fee generation based on plan type
- Online payment with receipt generation
- PDF export of fee reports
- Payment history tracking

### 4. Notifications
- Real-time alerts for attendance, fees, activities
- Email notifications for OTP and fee reminders
- Dashboard notification badges

## Security Features

- Password hashing with Werkzeug
- Session protection
- SQL injection prevention via parameterized queries
- CSRF protection
- Secure file upload validation
- Input sanitization
- Role-based route protection

## License

This project is for educational and demonstration purposes.

## Support

For any issues or questions, please refer to the project documentation or contact support.
=======
# Child-care-Management-System
The Web-Based Child Care Management System is a full-stack web application developed to simplify and streamline the management of child care centers. The system provides a secure and user-friendly platform for administrators, staff, parents, and caretakers to manage daily operations efficiently.
>>>>>>> 98087b3408865005964eeb7a642817303fdd853f
