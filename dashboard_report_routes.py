"""
Dashboard Report Routes
Add these routes to your Flask app (app.py)
"""

from flask import Flask, request, send_file, jsonify
from dashboard_reports import (
    generate_parent_pdf_report, generate_parent_docx_report,
    generate_staff_pdf_report, generate_staff_docx_report,
    generate_admin_pdf_report, generate_admin_docx_report
)
from datetime import datetime
from functools import wraps

# ============================================================
# REPORT GENERATION ROUTES
# ============================================================

@app.route('/parent/report/pdf')
@parent_required
def parent_report_pdf():
    """Generate Parent Dashboard PDF Report"""
    try:
        cursor = get_db_connection()
        
        # Get parent information
        cursor.execute("SELECT * FROM parent WHERE parent_id = %s", (session['id'],))
        parent = cursor.fetchone()
        
        # Get center name
        cursor.execute("SELECT center_name FROM centers WHERE center_id = %s", (parent['center_id'],))
        center = cursor.fetchone()
        
        parent['center_name'] = center['center_name'] if center else 'N/A'
        
        # Get children
        cursor.execute(
            "SELECT * FROM children WHERE parent_id = %s AND is_active = TRUE",
            (session['id'],)
        )
        parent['children'] = cursor.fetchall()
        
        # Get fees
        cursor.execute(
            "SELECT * FROM fees WHERE parent_id = %s ORDER BY fee_year DESC, fee_month DESC",
            (session['id'],)
        )
        fees = cursor.fetchall()
        
        # Enrich fees with child names
        parent_fees = []
        for fee in fees:
            cursor.execute("SELECT child_name FROM children WHERE child_id = %s", (fee['child_id'],))
            child = cursor.fetchone()
            fee['child_name'] = child['child_name'] if child else 'Unknown'
            parent_fees.append(fee)
        
        parent['fees'] = parent_fees
        
        cursor.close()
        
        # Generate PDF
        buffer = generate_parent_pdf_report(parent, cursor)
        buffer.seek(0)
        
        return send_file(
            buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'Parent_Report_{session["name"]}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
        )
    except Exception as e:
        print(f"Error generating parent PDF report: {str(e)}")
        flash('Error generating report. Please try again.', 'danger')
        return redirect(url_for('parent_dashboard'))


@app.route('/parent/report/docx')
@parent_required
def parent_report_docx():
    """Generate Parent Dashboard DOCX Report"""
    try:
        cursor = get_db_connection()
        
        # Get parent information
        cursor.execute("SELECT * FROM parent WHERE parent_id = %s", (session['id'],))
        parent = cursor.fetchone()
        
        # Get center name
        cursor.execute("SELECT center_name FROM centers WHERE center_id = %s", (parent['center_id'],))
        center = cursor.fetchone()
        
        parent['center_name'] = center['center_name'] if center else 'N/A'
        
        # Get children
        cursor.execute(
            "SELECT * FROM children WHERE parent_id = %s AND is_active = TRUE",
            (session['id'],)
        )
        parent['children'] = cursor.fetchall()
        
        # Get fees
        cursor.execute(
            "SELECT * FROM fees WHERE parent_id = %s ORDER BY fee_year DESC, fee_month DESC",
            (session['id'],)
        )
        fees = cursor.fetchall()
        
        # Enrich fees with child names
        parent_fees = []
        for fee in fees:
            cursor.execute("SELECT child_name FROM children WHERE child_id = %s", (fee['child_id'],))
            child = cursor.fetchone()
            fee['child_name'] = child['child_name'] if child else 'Unknown'
            parent_fees.append(fee)
        
        parent['fees'] = parent_fees
        
        cursor.close()
        
        # Generate DOCX
        doc = generate_parent_docx_report(parent)
        
        # Save to bytes
        from io import BytesIO
        buffer = BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        
        return send_file(
            buffer,
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            as_attachment=True,
            download_name=f'Parent_Report_{session["name"]}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.docx'
        )
    except Exception as e:
        print(f"Error generating parent DOCX report: {str(e)}")
        flash('Error generating report. Please try again.', 'danger')
        return redirect(url_for('parent_dashboard'))


@app.route('/staff/report/pdf')
@staff_required
def staff_report_pdf():
    """Generate Staff Dashboard PDF Report"""
    try:
        cursor = get_db_connection()
        
        # Get staff information
        cursor.execute("SELECT * FROM staff WHERE staff_id = %s", (session['id'],))
        staff = cursor.fetchone()
        
        # Get center information
        cursor.execute("SELECT * FROM centers WHERE center_id = %s", (staff['center_id'],))
        center = cursor.fetchone()
        
        staff['center_name'] = center['center_name'] if center else 'N/A'
        staff['location'] = center['location'] if center else 'N/A'
        
        # Get children in this center
        cursor.execute(
            """SELECT c.*, p.parent_name 
               FROM children c 
               JOIN parent p ON c.parent_id = p.parent_id 
               WHERE c.center_id = %s AND c.is_active = TRUE
               ORDER BY c.child_name""",
            (staff['center_id'],)
        )
        staff['children'] = cursor.fetchall()
        
        cursor.close()
        
        # Generate PDF
        buffer = generate_staff_pdf_report(staff, cursor)
        buffer.seek(0)
        
        return send_file(
            buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'Staff_Report_{session["name"]}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
        )
    except Exception as e:
        print(f"Error generating staff PDF report: {str(e)}")
        flash('Error generating report. Please try again.', 'danger')
        return redirect(url_for('staff_dashboard'))


@app.route('/staff/report/docx')
@staff_required
def staff_report_docx():
    """Generate Staff Dashboard DOCX Report"""
    try:
        cursor = get_db_connection()
        
        # Get staff information
        cursor.execute("SELECT * FROM staff WHERE staff_id = %s", (session['id'],))
        staff = cursor.fetchone()
        
        # Get center information
        cursor.execute("SELECT * FROM centers WHERE center_id = %s", (staff['center_id'],))
        center = cursor.fetchone()
        
        staff['center_name'] = center['center_name'] if center else 'N/A'
        staff['location'] = center['location'] if center else 'N/A'
        
        # Get children in this center
        cursor.execute(
            """SELECT c.*, p.parent_name 
               FROM children c 
               JOIN parent p ON c.parent_id = p.parent_id 
               WHERE c.center_id = %s AND c.is_active = TRUE
               ORDER BY c.child_name""",
            (staff['center_id'],)
        )
        staff['children'] = cursor.fetchall()
        
        cursor.close()
        
        # Generate DOCX
        doc = generate_staff_docx_report(staff)
        
        from io import BytesIO
        buffer = BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        
        return send_file(
            buffer,
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            as_attachment=True,
            download_name=f'Staff_Report_{session["name"]}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.docx'
        )
    except Exception as e:
        print(f"Error generating staff DOCX report: {str(e)}")
        flash('Error generating report. Please try again.', 'danger')
        return redirect(url_for('staff_dashboard'))


@app.route('/admin/report/pdf')
@admin_required
def admin_report_pdf():
    """Generate Admin Complete PDF Report"""
    try:
        cursor = get_db_connection()
        
        # Collect all data
        admin_data = {}
        
        # Statistics
        cursor.execute('SELECT COUNT(*) as total FROM children WHERE is_active = TRUE')
        admin_data['total_children'] = cursor.fetchone()['total']
        
        cursor.execute('SELECT COUNT(*) as total FROM staff WHERE is_active = TRUE')
        admin_data['total_staff'] = cursor.fetchone()['total']
        
        cursor.execute('SELECT COUNT(*) as total FROM parent WHERE is_active = TRUE')
        admin_data['total_parents'] = cursor.fetchone()['total']
        
        cursor.execute('SELECT COUNT(*) as total FROM centers')
        admin_data['total_centers'] = cursor.fetchone()['total']
        
        cursor.execute('SELECT COUNT(*) as total FROM fees')
        admin_data['total_fees'] = cursor.fetchone()['total']
        
        # Centers
        cursor.execute('SELECT * FROM centers ORDER BY center_name')
        admin_data['centers'] = cursor.fetchall()
        
        # Staff
        cursor.execute('''SELECT s.*, c.center_name FROM staff s 
                         LEFT JOIN centers c ON s.center_id = c.center_id 
                         WHERE s.is_active = TRUE ORDER BY s.staff_name''')
        admin_data['staff'] = cursor.fetchall()
        
        # Parents with child count
        cursor.execute('''SELECT p.*, COUNT(c.child_id) as child_count FROM parent p 
                         LEFT JOIN children c ON p.parent_id = c.parent_id AND c.is_active = TRUE
                         WHERE p.is_active = TRUE 
                         GROUP BY p.parent_id ORDER BY p.parent_name''')
        admin_data['parents'] = cursor.fetchall()
        
        # Children
        cursor.execute('''SELECT c.*, p.parent_name, ct.center_name FROM children c 
                         JOIN parent p ON c.parent_id = p.parent_id 
                         LEFT JOIN centers ct ON c.center_id = ct.center_id 
                         WHERE c.is_active = TRUE ORDER BY c.child_name''')
        admin_data['children'] = cursor.fetchall()
        
        # Financial data
        cursor.execute('SELECT COALESCE(SUM(total_amount), 0) as total FROM fees')
        admin_data['total_amount'] = float(cursor.fetchone()['total'])
        
        cursor.execute('SELECT COALESCE(SUM(amount_paid), 0) as total FROM fees')
        admin_data['total_paid'] = float(cursor.fetchone()['total'])
        
        cursor.execute('SELECT COALESCE(SUM(balance_due), 0) as total FROM fees')
        admin_data['total_balance'] = float(cursor.fetchone()['total'])
        
        if admin_data['total_amount'] > 0:
            admin_data['payment_percentage'] = (admin_data['total_paid'] / admin_data['total_amount']) * 100
        else:
            admin_data['payment_percentage'] = 0
        
        cursor.close()
        
        # Generate PDF
        buffer = generate_admin_pdf_report(admin_data, cursor)
        buffer.seek(0)
        
        return send_file(
            buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'Admin_Complete_Report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
        )
    except Exception as e:
        print(f"Error generating admin PDF report: {str(e)}")
        flash('Error generating report. Please try again.', 'danger')
        return redirect(url_for('admin_dashboard'))


@app.route('/admin/report/docx')
@admin_required
def admin_report_docx():
    """Generate Admin Complete DOCX Report"""
    try:
        cursor = get_db_connection()
        
        # Collect all data
        admin_data = {}
        
        # Statistics
        cursor.execute('SELECT COUNT(*) as total FROM children WHERE is_active = TRUE')
        admin_data['total_children'] = cursor.fetchone()['total']
        
        cursor.execute('SELECT COUNT(*) as total FROM staff WHERE is_active = TRUE')
        admin_data['total_staff'] = cursor.fetchone()['total']
        
        cursor.execute('SELECT COUNT(*) as total FROM parent WHERE is_active = TRUE')
        admin_data['total_parents'] = cursor.fetchone()['total']
        
        cursor.execute('SELECT COUNT(*) as total FROM centers')
        admin_data['total_centers'] = cursor.fetchone()['total']
        
        cursor.execute('SELECT COUNT(*) as total FROM fees')
        admin_data['total_fees'] = cursor.fetchone()['total']
        
        # Centers
        cursor.execute('SELECT * FROM centers ORDER BY center_name')
        admin_data['centers'] = cursor.fetchall()
        
        # Financial data
        cursor.execute('SELECT COALESCE(SUM(total_amount), 0) as total FROM fees')
        admin_data['total_amount'] = float(cursor.fetchone()['total'])
        
        cursor.execute('SELECT COALESCE(SUM(amount_paid), 0) as total FROM fees')
        admin_data['total_paid'] = float(cursor.fetchone()['total'])
        
        cursor.execute('SELECT COALESCE(SUM(balance_due), 0) as total FROM fees')
        admin_data['total_balance'] = float(cursor.fetchone()['total'])
        
        if admin_data['total_amount'] > 0:
            admin_data['payment_percentage'] = (admin_data['total_paid'] / admin_data['total_amount']) * 100
        else:
            admin_data['payment_percentage'] = 0
        
        cursor.close()
        
        # Generate DOCX
        doc = generate_admin_docx_report(admin_data)
        
        from io import BytesIO
        buffer = BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        
        return send_file(
            buffer,
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            as_attachment=True,
            download_name=f'Admin_Complete_Report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.docx'
        )
    except Exception as e:
        print(f"Error generating admin DOCX report: {str(e)}")
        flash('Error generating report. Please try again.', 'danger')
        return redirect(url_for('admin_dashboard'))


# ============================================================
# API ENDPOINTS FOR REPORT PREVIEW
# ============================================================

@app.route('/api/parent/report/preview')
@parent_required
def api_parent_report_preview():
    """Get parent report data as JSON"""
    try:
        cursor = get_db_connection()
        
        cursor.execute("SELECT * FROM parent WHERE parent_id = %s", (session['id'],))
        parent = cursor.fetchone()
        
        cursor.execute("SELECT center_name FROM centers WHERE center_id = %s", (parent['center_id'],))
        center = cursor.fetchone()
        
        cursor.execute("SELECT * FROM children WHERE parent_id = %s AND is_active = TRUE", (session['id'],))
        children = cursor.fetchall()
        
        cursor.execute("SELECT * FROM fees WHERE parent_id = %s ORDER BY fee_year DESC, fee_month DESC", (session['id'],))
        fees = cursor.fetchall()
        
        cursor.close()
        
        # Convert to dictionaries for JSON
        children_list = [dict(c) for c in children]
        fees_list = [dict(f) for f in fees]
        
        # Add child names to fees
        for fee in fees_list:
            for child in children_list:
                if child['child_id'] == fee['child_id']:
                    fee['child_name'] = child['child_name']
                    break
        
        return jsonify({
            'status': 'success',
            'parent': {
                'name': parent['parent_name'],
                'email': parent['parent_email'],
                'phone': parent['phone_number'],
                'center': center['center_name'] if center else 'N/A'
            },
            'children': children_list,
            'fees': fees_list,
            'summary': {
                'total_children': len(children_list),
                'total_fees_records': len(fees_list),
                'total_amount': sum(float(f['total_amount']) for f in fees_list),
                'total_paid': sum(float(f['amount_paid']) for f in fees_list),
                'total_balance': sum(float(f['balance_due']) for f in fees_list)
            }
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/staff/report/preview')
@staff_required
def api_staff_report_preview():
    """Get staff report data as JSON"""
    try:
        cursor = get_db_connection()
        
        cursor.execute("SELECT * FROM staff WHERE staff_id = %s", (session['id'],))
        staff = cursor.fetchone()
        
        cursor.execute("SELECT * FROM centers WHERE center_id = %s", (staff['center_id'],))
        center = cursor.fetchone()
        
        cursor.execute(
            """SELECT c.*, p.parent_name 
               FROM children c 
               JOIN parent p ON c.parent_id = p.parent_id 
               WHERE c.center_id = %s AND c.is_active = TRUE""",
            (staff['center_id'],)
        )
        children = cursor.fetchall()
        
        cursor.close()
        
        children_list = [dict(c) for c in children]
        
        return jsonify({
            'status': 'success',
            'staff': {
                'name': staff['staff_name'],
                'email': staff['staff_email'],
                'role': staff['role'],
                'center': center['center_name'] if center else 'N/A'
            },
            'children': children_list,
            'summary': {
                'total_children_in_center': len(children_list)
            }
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/admin/report/preview')
@admin_required
def api_admin_report_preview():
    """Get admin report data as JSON"""
    try:
        cursor = get_db_connection()
        
        # Get all statistics
        cursor.execute('SELECT COUNT(*) as total FROM children WHERE is_active = TRUE')
        total_children = cursor.fetchone()['total']
        
        cursor.execute('SELECT COUNT(*) as total FROM staff WHERE is_active = TRUE')
        total_staff = cursor.fetchone()['total']
        
        cursor.execute('SELECT COUNT(*) as total FROM parent WHERE is_active = TRUE')
        total_parents = cursor.fetchone()['total']
        
        cursor.execute('SELECT COUNT(*) as total FROM centers')
        total_centers = cursor.fetchone()['total']
        
        cursor.execute('SELECT COUNT(*) as total FROM fees')
        total_fees = cursor.fetchone()['total']
        
        cursor.execute('SELECT COALESCE(SUM(total_amount), 0) as total FROM fees')
        total_amount = float(cursor.fetchone()['total'])
        
        cursor.execute('SELECT COALESCE(SUM(amount_paid), 0) as total FROM fees')
        total_paid = float(cursor.fetchone()['total'])
        
        cursor.execute('SELECT COALESCE(SUM(balance_due), 0) as total FROM fees')
        total_balance = float(cursor.fetchone()['total'])
        
        cursor.close()
        
        payment_percentage = (total_paid / total_amount * 100) if total_amount > 0 else 0
        
        return jsonify({
            'status': 'success',
            'statistics': {
                'total_centers': total_centers,
                'total_staff': total_staff,
                'total_parents': total_parents,
                'total_children': total_children,
                'total_fee_records': total_fees
            },
            'financial': {
                'total_amount': total_amount,
                'total_paid': total_paid,
                'total_balance': total_balance,
                'payment_percentage': round(payment_percentage, 2)
            }
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500