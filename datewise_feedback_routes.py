# ============================================================
# datewise_feedback_routes.py
# Datewise Report  +  Feedback Module
# ============================================================
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify, send_file
from functools import wraps
import MySQLdb.cursors
import io
from datetime import datetime, date

# ReportLab for PDF export
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

datewise_feedback_bp = Blueprint('datewise_feedback', __name__)


# ─── shared helpers (re-declared so this file is self-contained) ──────────────

def _get_cursor(mysql):
    return mysql.connection.cursor(MySQLdb.cursors.DictCursor)


def _admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'loggedin' not in session or session.get('role') != 'admin':
            flash('Admin access required', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated


def _login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'loggedin' not in session:
            flash('Please login to access this page', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def _parent_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'loggedin' not in session or session.get('role') not in ['admin', 'parent']:
            flash('Parent access required', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated


# ─── inject mysql at registration time ────────────────────────────────────────

_mysql = None


def register(app, mysql):
    """Call this from app.py: register(app, mysql)"""
    global _mysql
    _mysql = mysql
    app.register_blueprint(datewise_feedback_bp)


# ============================================================
# DATEWISE REPORT
# ============================================================

@datewise_feedback_bp.route('/admin/datewise-report', methods=['GET'])
@_admin_required
def datewise_report():
    selected_date_str = request.args.get('date', date.today().isoformat())

    try:
        selected_date = datetime.strptime(selected_date_str, '%Y-%m-%d').date()
    except ValueError:
        selected_date = date.today()
        selected_date_str = selected_date.isoformat()

    cursor = _get_cursor(_mysql)

    # ── Attendance for the day ────────────────────────────────
    cursor.execute("""
        SELECT
            a.attendance_id,
            c.child_name,
            c.child_id,
            p.parent_name,
            ctr.center_name,
            a.check_in_time,
            a.check_out_time,
            a.status,
            a.notes,
            CONCAT(s.staff_name) AS marked_by
        FROM attendance a
        JOIN children c ON a.child_id = c.child_id
        JOIN parent p   ON c.parent_id = p.parent_id
        LEFT JOIN staff s   ON a.staff_id = s.staff_id
        LEFT JOIN centers ctr ON c.center_id = ctr.center_id
        WHERE a.date = %s
        ORDER BY ctr.center_name, c.child_name
    """, (selected_date,))
    attendance_records = cursor.fetchall()

    # ── Attendance summary ────────────────────────────────────
    att_summary = {'Present': 0, 'Absent': 0, 'Late': 0, 'Half-Day': 0, 'total': len(attendance_records)}
    for r in attendance_records:
        att_summary[r['status']] = att_summary.get(r['status'], 0) + 1

    # ── Activities for the day ────────────────────────────────
    cursor.execute("""
        SELECT
            act.activity_id,
            c.child_name,
            ctr.center_name,
            act.meal_plan,
            act.sleep_time,
            act.play_time,
            act.learning_notes,
            act.exercise_notes,
            act.health_notes,
            act.extra_notes,
            s.staff_name AS logged_by
        FROM activities act
        JOIN children c   ON act.child_id = c.child_id
        LEFT JOIN staff s ON act.staff_id = s.staff_id
        LEFT JOIN centers ctr ON c.center_id = ctr.center_id
        WHERE act.activity_date = %s
        ORDER BY ctr.center_name, c.child_name
    """, (selected_date,))
    activity_records = cursor.fetchall()

    # ── Payments made on the day ──────────────────────────────
    cursor.execute("""
        SELECT
            pay.receipt_id,
            pay.amount,
            pay.payment_method,
            DATE(pay.payment_date) AS pay_date,
            c.child_name,
            p.parent_name,
            f.fee_month,
            f.fee_year,
            f.status AS fee_status,
            ctr.center_name
        FROM payments pay
        JOIN fees f       ON pay.fee_id = f.fee_id
        JOIN children c   ON pay.child_id = c.child_id
        JOIN parent p     ON pay.parent_id = p.parent_id
        LEFT JOIN centers ctr ON c.center_id = ctr.center_id
        WHERE DATE(pay.payment_date) = %s
        ORDER BY pay.payment_date DESC
    """, (selected_date,))
    payment_records = cursor.fetchall()

    # ── Payment totals ────────────────────────────────────────
    total_collected = sum(float(r['amount']) for r in payment_records)

    cursor.close()

    return render_template(
        'reports/datewise_report.html',
        selected_date=selected_date,
        selected_date_str=selected_date_str,
        attendance_records=attendance_records,
        att_summary=att_summary,
        activity_records=activity_records,
        payment_records=payment_records,
        total_collected=total_collected,
    )


# ============================================================
# FEEDBACK MODULE
# ============================================================

# ── Parent: submit feedback ───────────────────────────────────────────────────

@datewise_feedback_bp.route('/feedback/submit', methods=['GET', 'POST'])
@_parent_required
def feedback_submit():
    parent_id = session['id']
    cursor = _get_cursor(_mysql)

    # Staff list (only staff at the same center as any of parent's children)
    cursor.execute("""
        SELECT DISTINCT s.staff_id, s.staff_name, s.role, ctr.center_name
        FROM staff s
        JOIN centers ctr ON s.center_id = ctr.center_id
        WHERE s.is_active = TRUE
          AND s.center_id IN (
              SELECT DISTINCT center_id FROM children WHERE parent_id = %s
          )
        ORDER BY s.staff_name
    """, (parent_id,))
    staff_list = cursor.fetchall()

    # Centers parent's children belong to
    cursor.execute("""
        SELECT DISTINCT ctr.center_id, ctr.center_name
        FROM centers ctr
        JOIN children c ON c.center_id = ctr.center_id
        WHERE c.parent_id = %s
    """, (parent_id,))
    center_list = cursor.fetchall()

    # Existing feedback by this parent (last 10)
    cursor.execute("""
        SELECT
            fb.feedback_id,
            fb.feedback_type,
            fb.target_id,
            fb.rating,
            fb.comment,
            fb.is_anonymous,
            fb.created_at,
            CASE
                WHEN fb.feedback_type = 'staff' THEN s.staff_name
                ELSE ctr.center_name
            END AS target_name
        FROM feedback fb
        LEFT JOIN staff s   ON fb.feedback_type = 'staff'   AND fb.target_id = s.staff_id
        LEFT JOIN centers ctr ON fb.feedback_type = 'service' AND fb.target_id = ctr.center_id
        WHERE fb.parent_id = %s
        ORDER BY fb.created_at DESC
        LIMIT 10
    """, (parent_id,))
    my_feedbacks = cursor.fetchall()

    cursor.close()

    if request.method == 'POST':
        feedback_type = request.form.get('feedback_type')
        target_id     = request.form.get('target_id')
        rating        = request.form.get('rating')
        comment       = request.form.get('comment', '').strip()
        is_anonymous  = 1 if request.form.get('is_anonymous') else 0

        # Basic validation
        if feedback_type not in ('staff', 'service') or not target_id or not rating:
            flash('Please fill in all required fields.', 'danger')
            return redirect(url_for('datewise_feedback.feedback_submit'))

        try:
            rating = int(rating)
            target_id = int(target_id)
            assert 1 <= rating <= 5
        except (ValueError, AssertionError):
            flash('Invalid rating value.', 'danger')
            return redirect(url_for('datewise_feedback.feedback_submit'))

        cursor = _get_cursor(_mysql)
        cursor.execute("""
            INSERT INTO feedback (parent_id, feedback_type, target_id, rating, comment, is_anonymous)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (parent_id, feedback_type, target_id, rating, comment or None, is_anonymous))
        _mysql.connection.commit()
        cursor.close()

        flash('Thank you! Your feedback has been submitted.', 'success')
        return redirect(url_for('datewise_feedback.feedback_submit'))

    return render_template(
        'feedback/submit.html',
        staff_list=staff_list,
        center_list=center_list,
        my_feedbacks=my_feedbacks,
    )


# ── Admin: view all feedback ──────────────────────────────────────────────────

@datewise_feedback_bp.route('/admin/feedback', methods=['GET'])
@_admin_required
def feedback_admin():
    filter_type   = request.args.get('type', '')       # 'staff' | 'service' | ''
    filter_target = request.args.get('target_id', '')

    cursor = _get_cursor(_mysql)

    where_clauses = []
    params = []
    if filter_type in ('staff', 'service'):
        where_clauses.append("fb.feedback_type = %s")
        params.append(filter_type)
    if filter_target:
        where_clauses.append("fb.target_id = %s")
        params.append(int(filter_target))

    where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    cursor.execute(f"""
        SELECT
            fb.feedback_id,
            fb.feedback_type,
            fb.target_id,
            fb.rating,
            fb.comment,
            fb.is_anonymous,
            fb.created_at,
            CASE WHEN fb.is_anonymous = 1 THEN 'Anonymous'
                 ELSE p.parent_name END AS submitted_by,
            CASE
                WHEN fb.feedback_type = 'staff'   THEN s.staff_name
                ELSE ctr.center_name
            END AS target_name
        FROM feedback fb
        JOIN parent p   ON fb.parent_id = p.parent_id
        LEFT JOIN staff s     ON fb.feedback_type = 'staff'   AND fb.target_id = s.staff_id
        LEFT JOIN centers ctr ON fb.feedback_type = 'service' AND fb.target_id = ctr.center_id
        {where_sql}
        ORDER BY fb.created_at DESC
    """, params)
    feedbacks = cursor.fetchall()

    # ── Aggregate: staff ratings ──────────────────────────────
    cursor.execute("""
        SELECT s.staff_id, s.staff_name,
               COUNT(fb.feedback_id) AS total,
               ROUND(AVG(fb.rating), 1) AS avg_rating
        FROM staff s
        LEFT JOIN feedback fb ON fb.feedback_type = 'staff' AND fb.target_id = s.staff_id
        WHERE s.is_active = TRUE
        GROUP BY s.staff_id, s.staff_name
        ORDER BY avg_rating DESC
    """)
    staff_ratings = cursor.fetchall()

    # ── Aggregate: center (service) ratings ──────────────────
    cursor.execute("""
        SELECT ctr.center_id, ctr.center_name,
               COUNT(fb.feedback_id) AS total,
               ROUND(AVG(fb.rating), 1) AS avg_rating
        FROM centers ctr
        LEFT JOIN feedback fb ON fb.feedback_type = 'service' AND fb.target_id = ctr.center_id
        GROUP BY ctr.center_id, ctr.center_name
        ORDER BY avg_rating DESC
    """)
    service_ratings = cursor.fetchall()

    # Filter dropdowns
    cursor.execute("SELECT staff_id, staff_name FROM staff WHERE is_active=TRUE ORDER BY staff_name")
    all_staff = cursor.fetchall()
    cursor.execute("SELECT center_id, center_name FROM centers ORDER BY center_name")
    all_centers = cursor.fetchall()

    cursor.close()

    return render_template(
        'feedback/admin_view.html',
        feedbacks=feedbacks,
        staff_ratings=staff_ratings,
        service_ratings=service_ratings,
        all_staff=all_staff,
        all_centers=all_centers,
        filter_type=filter_type,
        filter_target=filter_target,
    )


# ── API: feedback summary for a staff member (used by staff dashboard) ────────

@datewise_feedback_bp.route('/api/feedback/staff/<int:staff_id>')
@_login_required
def api_staff_feedback(staff_id):
    cursor = _get_cursor(_mysql)
    cursor.execute("""
        SELECT COUNT(*) AS total,
               ROUND(AVG(rating), 1) AS avg_rating,
               SUM(CASE WHEN rating = 5 THEN 1 ELSE 0 END) AS five_star,
               SUM(CASE WHEN rating = 1 THEN 1 ELSE 0 END) AS one_star
        FROM feedback
        WHERE feedback_type = 'staff' AND target_id = %s
    """, (staff_id,))
    row = cursor.fetchone()
    cursor.close()
    return jsonify(row)


# ============================================================
# DATEWISE REPORT — PDF DOWNLOAD
# ============================================================

def _build_datewise_pdf(selected_date, attendance_records, att_summary,
                         activity_records, payment_records, total_collected):
    """Build and return an in-memory PDF BytesIO for the datewise report."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=15*mm, rightMargin=15*mm,
        topMargin=15*mm, bottomMargin=15*mm,
        title=f"Datewise Report – {selected_date.strftime('%d %B %Y')}"
    )

    styles = getSampleStyleSheet()
    PRIMARY   = colors.HexColor('#4361ee')
    HEADER_BG = colors.HexColor('#4361ee')
    ALT_ROW   = colors.HexColor('#f0f4ff')
    LIGHT_BG  = colors.HexColor('#f8f9fa')
    SUCCESS   = colors.HexColor('#2ecc71')
    DANGER    = colors.HexColor('#e74c3c')
    WARNING   = colors.HexColor('#f39c12')
    INFO      = colors.HexColor('#3498db')
    WHITE     = colors.white
    DARK      = colors.HexColor('#212529')

    title_style = ParagraphStyle('Title2', parent=styles['Title'],
                                  fontSize=18, textColor=PRIMARY,
                                  spaceAfter=4, alignment=TA_CENTER)
    sub_style   = ParagraphStyle('Sub', parent=styles['Normal'],
                                  fontSize=10, textColor=colors.HexColor('#6c757d'),
                                  spaceAfter=2, alignment=TA_CENTER)
    sec_style   = ParagraphStyle('Sec', parent=styles['Heading2'],
                                  fontSize=12, textColor=WHITE,
                                  backColor=HEADER_BG, spaceBefore=10,
                                  spaceAfter=0, leftIndent=6, borderPad=4)
    cell_style  = ParagraphStyle('Cell', parent=styles['Normal'], fontSize=7.5,
                                  leading=10, wordWrap='CJK')
    bold_cell   = ParagraphStyle('BoldCell', parent=cell_style, fontName='Helvetica-Bold')

    def header_para(text):
        return Paragraph(f'<b>{text}</b>', ParagraphStyle('TH', parent=styles['Normal'],
                          fontSize=8, textColor=WHITE, fontName='Helvetica-Bold'))

    def cell(text):
        return Paragraph(str(text) if text else '—', cell_style)

    def bold(text):
        return Paragraph(f'<b>{text}</b>', bold_cell)

    STATUS_CLR = {'Present': SUCCESS, 'Absent': DANGER, 'Late': WARNING, 'Half-Day': INFO}

    story = []

    # ── Cover ────────────────────────────────────────────────
    story.append(Spacer(1, 8*mm))
    story.append(Paragraph("Child Care Management System", sub_style))
    story.append(Paragraph("Datewise Report", title_style))
    story.append(Paragraph(selected_date.strftime('%A, %d %B %Y'), sub_style))
    story.append(HRFlowable(width='100%', thickness=1.5, color=PRIMARY, spaceAfter=8))

    # ── Summary stat boxes ───────────────────────────────────
    stat_data = [[
        bold(str(att_summary.get('Present', 0))),
        bold(str(att_summary.get('Absent', 0))),
        bold(str(len(activity_records))),
        bold(f'Rs.{total_collected:,.0f}'),
    ],[
        cell('Present'), cell('Absent'), cell('Activity Logs'), cell('Total Collected'),
    ]]
    stat_tbl = Table(stat_data, colWidths=['25%','25%','25%','25%'])
    stat_tbl.setStyle(TableStyle([
        ('BACKGROUND',  (0,0),(0,0), SUCCESS),
        ('BACKGROUND',  (1,0),(1,0), DANGER),
        ('BACKGROUND',  (2,0),(2,0), INFO),
        ('BACKGROUND',  (3,0),(3,0), WARNING),
        ('TEXTCOLOR',   (0,0),(3,0), WHITE),
        ('TEXTCOLOR',   (0,1),(3,1), DARK),
        ('ALIGN',       (0,0),(3,1), 'CENTER'),
        ('FONTSIZE',    (0,0),(3,0), 16),
        ('FONTSIZE',    (0,1),(3,1), 8),
        ('TOPPADDING',  (0,0),(3,0), 10),
        ('BOTTOMPADDING',(0,0),(3,0), 6),
        ('TOPPADDING',  (0,1),(3,1), 4),
        ('BOTTOMPADDING',(0,1),(3,1), 10),
        ('ROUNDEDCORNERS', [4]),
        ('GRID', (0,0),(3,1), 0.5, colors.white),
    ]))
    story.append(stat_tbl)
    story.append(Spacer(1, 8*mm))

    # ─────────────────────────────────────────────────────────
    # SECTION 1: ATTENDANCE
    # ─────────────────────────────────────────────────────────
    story.append(Paragraph("  Attendance", sec_style))
    story.append(Spacer(1, 2*mm))

    if attendance_records:
        att_headers = ['Child', 'Parent', 'Center', 'Check-In', 'Check-Out', 'Status', 'Marked By']
        att_rows = [[header_para(h) for h in att_headers]]
        for i, r in enumerate(attendance_records):
            bg = ALT_ROW if i % 2 == 0 else WHITE
            status_clr = STATUS_CLR.get(r['status'], INFO)
            row = [
                bold(r['child_name']),
                cell(r['parent_name']),
                cell(r['center_name'] or ''),
                cell(str(r['check_in_time'])  if r['check_in_time']  else '—'),
                cell(str(r['check_out_time']) if r['check_out_time'] else '—'),
                Paragraph(f'<b>{r["status"]}</b>',
                          ParagraphStyle('S', parent=cell_style, textColor=status_clr,
                                         fontName='Helvetica-Bold')),
                cell(r['marked_by'] or '—'),
            ]
            att_rows.append(row)

        att_tbl = Table(att_rows, colWidths=[90, 80, 80, 52, 55, 48, 70],
                        repeatRows=1)
        att_style = TableStyle([
            ('BACKGROUND',   (0,0),(-1,0), HEADER_BG),
            ('TEXTCOLOR',    (0,0),(-1,0), WHITE),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[ALT_ROW, WHITE]),
            ('FONTSIZE',     (0,0),(-1,-1), 7.5),
            ('GRID',         (0,0),(-1,-1), 0.3, colors.HexColor('#dee2e6')),
            ('TOPPADDING',   (0,0),(-1,-1), 4),
            ('BOTTOMPADDING',(0,0),(-1,-1), 4),
            ('LEFTPADDING',  (0,0),(-1,-1), 5),
        ])
        att_tbl.setStyle(att_style)
        story.append(att_tbl)
    else:
        story.append(Paragraph('<i>No attendance records for this date.</i>', cell_style))

    story.append(Spacer(1, 8*mm))

    # ─────────────────────────────────────────────────────────
    # SECTION 2: ACTIVITIES
    # ─────────────────────────────────────────────────────────
    story.append(Paragraph("  Activity Logs", sec_style))
    story.append(Spacer(1, 2*mm))

    if activity_records:
        act_headers = ['Child', 'Center', 'Meals', 'Sleep', 'Play', 'Learning', 'Health', 'By']
        act_rows = [[header_para(h) for h in act_headers]]
        for i, a in enumerate(activity_records):
            bg = ALT_ROW if i % 2 == 0 else WHITE
            health_clr = WARNING if a['health_notes'] and any(
                w in (a['health_notes'] or '').lower() for w in ['cough','fever','sick','ill']
            ) else SUCCESS
            act_rows.append([
                bold(a['child_name']),
                cell(a['center_name'] or ''),
                cell(a['meal_plan'] or ''),
                cell(a['sleep_time'] or ''),
                cell(a['play_time'] or ''),
                cell(a['learning_notes'] or ''),
                Paragraph(a['health_notes'] or '—',
                          ParagraphStyle('H', parent=cell_style, textColor=health_clr)),
                cell(a['logged_by'] or ''),
            ])

        act_tbl = Table(act_rows, colWidths=[70, 65, 80, 45, 45, 80, 50, 45],
                        repeatRows=1)
        act_tbl.setStyle(TableStyle([
            ('BACKGROUND',    (0,0),(-1,0), HEADER_BG),
            ('TEXTCOLOR',     (0,0),(-1,0), WHITE),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[ALT_ROW, WHITE]),
            ('FONTSIZE',      (0,0),(-1,-1), 7.5),
            ('GRID',          (0,0),(-1,-1), 0.3, colors.HexColor('#dee2e6')),
            ('TOPPADDING',    (0,0),(-1,-1), 4),
            ('BOTTOMPADDING', (0,0),(-1,-1), 4),
            ('LEFTPADDING',   (0,0),(-1,-1), 5),
        ]))
        story.append(act_tbl)
    else:
        story.append(Paragraph('<i>No activity logs for this date.</i>', cell_style))

    story.append(Spacer(1, 8*mm))

    # ─────────────────────────────────────────────────────────
    # SECTION 3: PAYMENTS
    # ─────────────────────────────────────────────────────────
    story.append(Paragraph("  Payments Received", sec_style))
    story.append(Spacer(1, 2*mm))

    if payment_records:
        pay_headers = ['Receipt ID', 'Child', 'Parent', 'Center', 'Period', 'Amount', 'Method', 'Status']
        pay_rows = [[header_para(h) for h in pay_headers]]
        fee_clr_map = {'Paid': SUCCESS, 'Partial': WARNING, 'Pending': INFO, 'Overdue': DANGER}
        for i, p in enumerate(payment_records):
            clr = fee_clr_map.get(p['fee_status'], DARK)
            pay_rows.append([
                cell(p['receipt_id']),
                bold(p['child_name']),
                cell(p['parent_name']),
                cell(p['center_name'] or ''),
                cell(f"{p['fee_month']} {p['fee_year']}"),
                bold(f"Rs.{float(p['amount']):,.2f}"),
                cell(p['payment_method']),
                Paragraph(p['fee_status'],
                          ParagraphStyle('FS', parent=cell_style, textColor=clr,
                                         fontName='Helvetica-Bold')),
            ])
        # Total row
        pay_rows.append([
            Paragraph('<b>TOTAL</b>', bold_cell), cell(''), cell(''), cell(''),
            cell(''), bold(f"Rs.{total_collected:,.2f}"), cell(''), cell(''),
        ])

        pay_tbl = Table(pay_rows, colWidths=[72, 72, 72, 72, 52, 62, 52, 46],
                        repeatRows=1)
        pay_tbl.setStyle(TableStyle([
            ('BACKGROUND',    (0,0),(-1,0), HEADER_BG),
            ('TEXTCOLOR',     (0,0),(-1,0), WHITE),
            ('ROWBACKGROUNDS',(0,1),(-2,-1),[ALT_ROW, WHITE]),
            ('BACKGROUND',    (0,-1),(-1,-1), LIGHT_BG),
            ('FONTSIZE',      (0,0),(-1,-1), 7.5),
            ('GRID',          (0,0),(-1,-1), 0.3, colors.HexColor('#dee2e6')),
            ('TOPPADDING',    (0,0),(-1,-1), 4),
            ('BOTTOMPADDING', (0,0),(-1,-1), 4),
            ('LEFTPADDING',   (0,0),(-1,-1), 5),
        ]))
        story.append(pay_tbl)
    else:
        story.append(Paragraph('<i>No payments received on this date.</i>', cell_style))

    # ── Footer ───────────────────────────────────────────────
    story.append(Spacer(1, 10*mm))
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#dee2e6')))
    story.append(Paragraph(
        f'Generated on {datetime.now().strftime("%d %B %Y at %I:%M %p")} &nbsp;|&nbsp; Child Care Management System',
        ParagraphStyle('Footer', parent=styles['Normal'], fontSize=7,
                       textColor=colors.HexColor('#adb5bd'), alignment=TA_CENTER, spaceBefore=4)
    ))

    doc.build(story)
    buf.seek(0)
    return buf


@datewise_feedback_bp.route('/admin/datewise-report/pdf')
@_admin_required
def datewise_report_pdf():
    selected_date_str = request.args.get('date', date.today().isoformat())
    try:
        selected_date = datetime.strptime(selected_date_str, '%Y-%m-%d').date()
    except ValueError:
        selected_date = date.today()
        selected_date_str = selected_date.isoformat()

    cursor = _get_cursor(_mysql)

    cursor.execute("""
        SELECT a.attendance_id, c.child_name, p.parent_name, ctr.center_name,
               a.check_in_time, a.check_out_time, a.status, a.notes,
               s.staff_name AS marked_by
        FROM attendance a
        JOIN children c ON a.child_id = c.child_id
        JOIN parent p   ON c.parent_id = p.parent_id
        LEFT JOIN staff s   ON a.staff_id = s.staff_id
        LEFT JOIN centers ctr ON c.center_id = ctr.center_id
        WHERE a.date = %s ORDER BY ctr.center_name, c.child_name
    """, (selected_date,))
    attendance_records = cursor.fetchall()

    att_summary = {'Present':0,'Absent':0,'Late':0,'Half-Day':0,'total':len(attendance_records)}
    for r in attendance_records:
        att_summary[r['status']] = att_summary.get(r['status'], 0) + 1

    cursor.execute("""
        SELECT c.child_name, ctr.center_name, act.meal_plan, act.sleep_time,
               act.play_time, act.learning_notes, act.health_notes, s.staff_name AS logged_by
        FROM activities act
        JOIN children c   ON act.child_id = c.child_id
        LEFT JOIN staff s ON act.staff_id = s.staff_id
        LEFT JOIN centers ctr ON c.center_id = ctr.center_id
        WHERE act.activity_date = %s ORDER BY ctr.center_name, c.child_name
    """, (selected_date,))
    activity_records = cursor.fetchall()

    cursor.execute("""
        SELECT pay.receipt_id, pay.amount, pay.payment_method,
               c.child_name, p.parent_name, f.fee_month, f.fee_year,
               f.status AS fee_status, ctr.center_name
        FROM payments pay
        JOIN fees f       ON pay.fee_id = f.fee_id
        JOIN children c   ON pay.child_id = c.child_id
        JOIN parent p     ON pay.parent_id = p.parent_id
        LEFT JOIN centers ctr ON c.center_id = ctr.center_id
        WHERE DATE(pay.payment_date) = %s ORDER BY pay.payment_date DESC
    """, (selected_date,))
    payment_records = cursor.fetchall()
    cursor.close()

    total_collected = sum(float(r['amount']) for r in payment_records)

    pdf_buf = _build_datewise_pdf(
        selected_date, attendance_records, att_summary,
        activity_records, payment_records, total_collected
    )
    filename = f"Datewise_Report_{selected_date_str}.pdf"
    return send_file(pdf_buf, mimetype='application/pdf',
                     as_attachment=True, download_name=filename)
