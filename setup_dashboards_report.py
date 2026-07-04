#!/usr/bin/env python3
"""
Dashboard Reports Integration Setup Script
Automatically integrates report generation into your Flask app
"""

import os
import sys
import subprocess
from pathlib import Path

# Colors for terminal output
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_header(text):
    print(f"\n{Colors.HEADER}{Colors.BOLD}{text}{Colors.ENDC}")

def print_success(text):
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")

def print_error(text):
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")

def print_info(text):
    print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")

def print_warning(text):
    print(f"{Colors.WARNING}⚠ {text}{Colors.ENDC}")

def check_python_version():
    """Check if Python version is 3.7 or higher"""
    print_header("1. Checking Python Version")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 7:
        print_success(f"Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print_error(f"Python 3.7+ required, found {version.major}.{version.minor}")
        return False

def check_flask_installation():
    """Check if Flask is installed"""
    print_header("2. Checking Flask Installation")
    try:
        import flask
        print_success(f"Flask {flask.__version__} is installed")
        return True
    except ImportError:
        print_error("Flask not found. Install with: pip install flask")
        return False

def check_required_packages():
    """Check and install required packages"""
    print_header("3. Checking Required Packages")
    required_packages = {
        'docx': 'python-docx',
        'reportlab': 'reportlab',
        'MySQLdb': 'mysqlclient',
        'flask_mysqldb': 'flask-mysqldb'
    }
    
    missing_packages = []
    
    for module, package_name in required_packages.items():
        try:
            __import__(module)
            print_success(f"{package_name} is installed")
        except ImportError:
            print_warning(f"{package_name} not found")
            missing_packages.append(package_name)
    
    if missing_packages:
        print_info(f"Installing missing packages: {', '.join(missing_packages)}")
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install'] + missing_packages)
            print_success("All required packages installed successfully")
            return True
        except subprocess.CalledProcessError:
            print_error("Failed to install packages. Install manually with:")
            print(f"  pip install {' '.join(missing_packages)}")
            return False
    else:
        print_success("All required packages are installed")
        return True

def check_flask_project_structure():
    """Check if we're in a Flask project"""
    print_header("4. Checking Flask Project Structure")
    
    if os.path.exists('app.py'):
        print_success("Found app.py")
        return True
    elif os.path.exists('run.py'):
        print_info("Found run.py instead of app.py")
        return 'run.py'
    else:
        print_error("Flask app file not found (looking for app.py or run.py)")
        return False

def check_template_files():
    """Check if dashboard template files exist"""
    print_header("5. Checking Dashboard Templates")
    
    templates_dir = 'templates'
    required_templates = [
        'dashboard_parent.html',
        'dashboard_staff.html',
        'dashboard_admin.html'
    ]
    
    found_all = True
    for template in required_templates:
        path = os.path.join(templates_dir, template)
        if os.path.exists(path):
            print_success(f"Found {template}")
        else:
            print_warning(f"Not found: {template}")
            found_all = False
    
    return found_all

def verify_report_files():
    """Verify report module files are present"""
    print_header("6. Verifying Report Module Files")
    
    required_files = [
        'dashboard_reports.py',
        'dashboard_report_routes.py'
    ]
    
    found_all = True
    for file in required_files:
        if os.path.exists(file):
            print_success(f"Found {file}")
        else:
            print_error(f"Missing {file}")
            found_all = False
    
    return found_all

def check_app_py_import():
    """Check if report routes are imported in app.py"""
    print_header("7. Checking app.py Imports")
    
    with open('app.py', 'r') as f:
        content = f.read()
    
    if 'from dashboard_report_routes import' in content:
        print_success("Report routes already imported in app.py")
        return True
    else:
        print_warning("Report routes not imported in app.py")
        return False

def add_import_to_app():
    """Add report routes import to app.py"""
    print_header("8. Adding Report Routes Import")
    
    app_file = 'app.py'
    
    with open(app_file, 'r') as f:
        content = f.read()
    
    if 'from dashboard_report_routes import' in content:
        print_success("Import already present in app.py")
        return True
    
    # Find the right place to add import (after other imports)
    lines = content.split('\n')
    insert_index = 0
    
    for i, line in enumerate(lines):
        if line.startswith('from ') or line.startswith('import '):
            insert_index = i + 1
    
    # Add the import
    import_line = 'from dashboard_report_routes import *'
    lines.insert(insert_index, import_line)
    
    with open(app_file, 'w') as f:
        f.write('\n'.join(lines))
    
    print_success(f"Added '{import_line}' to app.py at line {insert_index}")
    return True

def generate_setup_summary():
    """Generate a summary of the setup"""
    print_header("SETUP SUMMARY")
    
    summary = """
Dashboard Report Integration is ready!

✓ REPORT GENERATION ENDPOINTS:
  Parent Dashboard:
    - GET /parent/report/pdf          Download parent report as PDF
    - GET /parent/report/docx         Download parent report as Word

  Staff Dashboard:
    - GET /staff/report/pdf           Download staff report as PDF
    - GET /staff/report/docx          Download staff report as Word

  Admin Dashboard:
    - GET /admin/report/pdf           Download admin report as PDF
    - GET /admin/report/docx          Download admin report as Word

✓ API ENDPOINTS:
  - GET /api/parent/report/preview    Get parent report data as JSON
  - GET /api/staff/report/preview     Get staff report data as JSON
  - GET /api/admin/report/preview     Get admin report data as JSON

📝 NEXT STEPS:
1. Add report buttons to your dashboard HTML templates
2. Restart your Flask application
3. Test report generation on each dashboard

📚 DOCUMENTATION:
  - See REPORT_IMPLEMENTATION_GUIDE.md for detailed instructions
  - See REPORT_INTEGRATION_GUIDE.html for HTML snippets

🎉 Setup Complete! You're ready to generate reports.
"""
    print(summary)

def run_setup():
    """Run the complete setup"""
    print(f"\n{Colors.BOLD}{Colors.HEADER}=" * 50)
    print(f"Dashboard Reports Integration Setup{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}=" * 50)
    
    checks = [
        ("Python Version", check_python_version),
        ("Flask Installation", check_flask_installation),
        ("Required Packages", check_required_packages),
        ("Flask Project Structure", check_flask_project_structure),
        ("Dashboard Templates", check_template_files),
        ("Report Module Files", verify_report_files),
        ("Current App Configuration", check_app_py_import),
    ]
    
    all_passed = True
    
    for name, check_func in checks:
        try:
            result = check_func()
            if result is False:
                all_passed = False
        except Exception as e:
            print_error(f"Error in {name}: {str(e)}")
            all_passed = False
    
    # Add import if not present
    try:
        if not check_app_py_import():
            add_import_to_app()
    except Exception as e:
        print_error(f"Error adding import: {str(e)}")
    
    print_header("SETUP VERIFICATION")
    
    if all_passed:
        print_success("All checks passed!")
        generate_setup_summary()
        return 0
    else:
        print_warning("Some checks failed. Please review the errors above.")
        print_info("Run this script again after fixing any issues.")
        return 1

if __name__ == "__main__":
    exit_code = run_setup()
    sys.exit(exit_code)