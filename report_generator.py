import io
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from datetime import datetime

# ============================================================
# COLOR SCHEME
# ============================================================
PRIMARY     = colors.HexColor('#4e73df')
SUCCESS     = colors.HexColor('#1cc88a')
INFO        = colors.HexColor('#36b9cc')
WARNING     = colors.HexColor('#f6c23e')
DANGER      = colors.HexColor('#e74a3b')
DARK        = colors.HexColor('#2c3e50')
LIGHT_BLUE  = colors.HexColor('#eaf0fb')
LIGHT_GREEN = colors.HexColor('#eafaf1')
LIGHT_GRAY  = colors.HexColor('#f8f9fc')
WHITE       = colors.white

# ============================================================
# COMMON STYLES
# ============================================================
def get_styles():
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'ReportTitle',
        parent=styles['Heading1'],
        fontSize=20,
        textColor=WHITE,
        alignment=TA_CENTER,
        spaceAfter=6,
        fontName='Helvetica-Bold'
    )
    subtitle_style = ParagraphStyle(
        'SubTitle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#888888'),
        alignment=TA_CENTER,
        spaceAfter=4
    )
    section_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontSize=12,
        textColor=WHITE,
        alignment=TA_LEFT,
        spaceBefore=12,
        spaceAfter=6,
        fontName='Helvetica-Bold',
        leftIndent=8
    )
    return styles, title_style, subtitle_style, section_style


def build_header(elements, title, subtitle, color):
    """Build a colored header box"""
    header_data = [[Paragraph(f'<font color="white"><b>{title}</b></font>',
                               ParagraphStyle('h', fontSize=18, alignment=TA_CENTER, fontName='Helvetica-Bold'))]]
    header_table = Table(header_data, colWidths=[7.2*inch])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), color),
        ('TOPPADDING', (0,0), (-1,-1), 16),
        ('BOTTOMPADDING', (0,0), (-1,-1), 16),
        ('LEFTPADDING', (0,0), (-1,-1), 20),
        ('RIGHTPADDING', (0,0), (-1,-1), 20),
        ('ROUNDEDCORNERS', [8]),
    ]))
    elements.append(header_table)

    sub_data = [[Paragraph(subtitle, ParagraphStyle('s', fontSize=9, textColor=colors.HexColor('#666666'), alignment=TA_CENTER))]]
    sub_table = Table(sub_data, colWidths=[7.2*inch])
    sub_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), LIGHT_GRAY),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(sub_table)
    elements.append(Spacer(1, 16))


def build_section_header(elements, text, color):
    """Colored section header"""
    data = [[Paragraph(f'<font color="white"><b>{text}</b></font>',
                        ParagraphStyle('sh', fontSize=11, fontName='Helvetica-Bold'))]]
    t = Table(data, colWidths=[7.2*inch])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), color),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 12),
    ]))
    elements.append(t)


def style_table(table, header_color, alt_color=None):
    """Apply consistent table styling"""
    if alt_color is None:
        alt_color = LIGHT_GRAY
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), header_color),
        ('TEXTCOLOR', (0,0), (-1,0), WHITE),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 9),
        ('FONTSIZE', (0,1), (-1,-1), 8),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor('#cccccc')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [WHITE, alt_color]),
        ('LINEBELOW', (0,0), (-1,0), 1.5, header_color),
    ]))
    return table


# ============================================================
# 1. STAFF REPORT (Center-wise)
# ============================================================
def generate_staff_report(cursor):
    cursor.execute("SELECT center_id, center_name FROM centers ORDER BY center_name")
    centers = cursor.fetchall()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                             leftMargin=0.6*inch, rightMargin=0.6*inch,
                             topMargin=0.6*inch, bottomMargin=0.6*inch)
    elements = []

    build_header(elements, 'Staff Report',
                 f'Generated on {datetime.now().strftime("%d %B %Y, %I:%M %p")}  |  All Active Staff',
                 PRIMARY)

    for center in centers:
        cursor.execute("""
            SELECT s.staff_name, s.staff_email, s.phone_number, s.role,
                   s.gender, s.qualification, s.joining_date
            FROM staff s
            WHERE s.center_id = %s AND s.is_active = TRUE
            ORDER BY s.staff_name
        """, (center['center_id'],))
        staff_list = cursor.fetchall()

        build_section_header(elements, f"  Center: {center['center_name']}  ({len(staff_list)} Staff)", PRIMARY)
        elements.append(Spacer(1, 4))

        if staff_list:
            data = [['Name', 'Email', 'Phone', 'Role', 'Gender', 'Qualification', 'Joining Date']]
            for s in staff_list:
                data.append([
                    s['staff_name'],
                    s['staff_email'],
                    s['phone_number'] or '-',
                    s['role'] or '-',
                    s['gender'] or '-',
                    s['qualification'] or '-',
                    str(s['joining_date']) if s['joining_date'] else '-',
                ])
            t = Table(data, colWidths=[1.1*inch, 1.5*inch, 0.9*inch, 0.7*inch, 0.7*inch, 1.0*inch, 0.9*inch])
            style_table(t, PRIMARY, LIGHT_BLUE)
            elements.append(t)
        else:
            elements.append(Paragraph('No staff assigned to this center.',
                                       ParagraphStyle('na', fontSize=9, textColor=colors.grey, leftIndent=8)))

        elements.append(Spacer(1, 12))

    doc.build(elements)
    return buffer


# ============================================================
# 2. CHILDREN WITH PARENTS REPORT (Center-wise)
# ============================================================
def generate_children_with_parents_report(cursor):
    cursor.execute("SELECT center_id, center_name FROM centers ORDER BY center_name")
    centers = cursor.fetchall()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                             leftMargin=0.6*inch, rightMargin=0.6*inch,
                             topMargin=0.6*inch, bottomMargin=0.6*inch)
    elements = []

    build_header(elements, 'Children & Parents Report',
                 f'Generated on {datetime.now().strftime("%d %B %Y, %I:%M %p")}  |  All Active Children',
                 SUCCESS)

    for center in centers:
        cursor.execute("""
            SELECT c.child_name, c.dob, c.gender, c.blood_group, c.plan_type,
                   p.parent_name, p.phone_number, p.parent_email
            FROM children c
            JOIN parent p ON c.parent_id = p.parent_id
            WHERE c.center_id = %s AND c.is_active = TRUE
            ORDER BY c.child_name
        """, (center['center_id'],))
        children = cursor.fetchall()

        build_section_header(elements, f"  Center: {center['center_name']}  ({len(children)} Children)", SUCCESS)
        elements.append(Spacer(1, 4))

        if children:
            data = [['Child Name', 'DOB', 'Gender', 'Blood', 'Plan', 'Parent', 'Phone']]
            for c in children:
                data.append([
                    c['child_name'],
                    str(c['dob']) if c['dob'] else '-',
                    c['gender'] or '-',
                    c['blood_group'] or '-',
                    c['plan_type'] or '-',
                    c['parent_name'],
                    c['phone_number'] or '-',
                ])
            t = Table(data, colWidths=[1.1*inch, 0.85*inch, 0.7*inch, 0.6*inch, 0.8*inch, 1.1*inch, 0.95*inch])
            style_table(t, SUCCESS, LIGHT_GREEN)
            elements.append(t)
        else:
            elements.append(Paragraph('No children in this center.',
                                       ParagraphStyle('na', fontSize=9, textColor=colors.grey, leftIndent=8)))

        elements.append(Spacer(1, 12))

    doc.build(elements)
    return buffer


# ============================================================
# 3. FEES & PAYMENT REPORT (Center-wise)
# ============================================================
def generate_fees_payment_report(cursor):
    cursor.execute("SELECT center_id, center_name FROM centers ORDER BY center_name")
    centers = cursor.fetchall()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                             leftMargin=0.6*inch, rightMargin=0.6*inch,
                             topMargin=0.6*inch, bottomMargin=0.6*inch)
    elements = []

    build_header(elements, 'Fees & Payment Report',
                 f'Generated on {datetime.now().strftime("%d %B %Y, %I:%M %p")}  |  All Fee Records',
                 WARNING)

    for center in centers:
        cursor.execute("""
            SELECT c.child_name, p.parent_name, f.fee_month, f.fee_year,
                   f.total_amount, f.amount_paid, f.balance_due, f.status
            FROM fees f
            JOIN children c ON f.child_id = c.child_id
            JOIN parent p ON f.parent_id = p.parent_id
            WHERE c.center_id = %s
            ORDER BY f.fee_year DESC, c.child_name
        """, (center['center_id'],))
        fees = cursor.fetchall()

        build_section_header(elements, f"  Center: {center['center_name']}  ({len(fees)} Records)", WARNING)
        elements.append(Spacer(1, 4))

        if fees:
            data = [['Child', 'Parent', 'Month', 'Year', 'Total (Rs)', 'Paid (Rs)', 'Balance (Rs)', 'Status']]
            for f in fees:
                status = f['status'] or '-'
                data.append([
                    f['child_name'],
                    f['parent_name'],
                    f['fee_month'] or '-',
                    str(f['fee_year']) if f['fee_year'] else '-',
                    f'{f["total_amount"]:,.0f}',
                    f'{f["amount_paid"]:,.0f}',
                    f'{f["balance_due"]:,.0f}',
                    status,
                ])
            t = Table(data, colWidths=[1.0*inch, 1.0*inch, 0.7*inch, 0.5*inch, 0.85*inch, 0.85*inch, 0.85*inch, 0.65*inch])
            ts = TableStyle([
                ('BACKGROUND', (0,0), (-1,0), WARNING),
                ('TEXTCOLOR', (0,0), (-1,0), DARK),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('FONTSIZE', (0,0), (-1,0), 9),
                ('FONTSIZE', (0,1), (-1,-1), 8),
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('TOPPADDING', (0,0), (-1,-1), 6),
                ('BOTTOMPADDING', (0,0), (-1,-1), 6),
                ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor('#cccccc')),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [WHITE, colors.HexColor('#fffde7')]),
            ])
            t.setStyle(ts)
            elements.append(t)
        else:
            elements.append(Paragraph('No fee records for this center.',
                                       ParagraphStyle('na', fontSize=9, textColor=colors.grey, leftIndent=8)))

        elements.append(Spacer(1, 12))

    doc.build(elements)
    return buffer


# ============================================================
# 4. PARENTS & CHILDREN REPORT (Center-wise)
# ============================================================
def generate_parent_children_report(cursor):
    cursor.execute("SELECT center_id, center_name FROM centers ORDER BY center_name")
    centers = cursor.fetchall()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                             leftMargin=0.6*inch, rightMargin=0.6*inch,
                             topMargin=0.6*inch, bottomMargin=0.6*inch)
    elements = []

    build_header(elements, 'Parents & Children Report',
                 f'Generated on {datetime.now().strftime("%d %B %Y, %I:%M %p")}  |  All Active Parents',
                 INFO)

    for center in centers:
        cursor.execute("""
            SELECT p.parent_name, p.parent_email, p.phone_number, p.relationship,
                   COUNT(c.child_id) as child_count,
                   GROUP_CONCAT(c.child_name ORDER BY c.child_name SEPARATOR ', ') as children
            FROM parent p
            LEFT JOIN children c ON p.parent_id = c.parent_id AND c.is_active = TRUE
            WHERE p.is_active = TRUE AND p.center_id = %s
            GROUP BY p.parent_id
            ORDER BY p.parent_name
        """, (center['center_id'],))
        parents = cursor.fetchall()

        build_section_header(elements, f"  Center: {center['center_name']}  ({len(parents)} Parents)", INFO)
        elements.append(Spacer(1, 4))

        if parents:
            data = [['Parent Name', 'Email', 'Phone', 'Relationship', 'Children Count', 'Children Names']]
            for p in parents:
                data.append([
                    p['parent_name'],
                    p['parent_email'],
                    p['phone_number'] or '-',
                    p['relationship'] or '-',
                    str(p['child_count']),
                    p['children'] or 'None',
                ])
            t = Table(data, colWidths=[1.1*inch, 1.4*inch, 0.85*inch, 0.85*inch, 0.75*inch, 1.4*inch])
            style_table(t, INFO, colors.HexColor('#e8f8fd'))
            elements.append(t)
        else:
            elements.append(Paragraph('No parents registered in this center.',
                                       ParagraphStyle('na', fontSize=9, textColor=colors.grey, leftIndent=8)))

        elements.append(Spacer(1, 12))

    doc.build(elements)
    return buffer


# ============================================================
# 5. STAFF & CHILDREN REPORT (Center-wise)
# ============================================================
def generate_staff_children_report(cursor):
    cursor.execute("SELECT center_id, center_name FROM centers ORDER BY center_name")
    centers = cursor.fetchall()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                             leftMargin=0.6*inch, rightMargin=0.6*inch,
                             topMargin=0.6*inch, bottomMargin=0.6*inch)
    elements = []

    build_header(elements, 'Staff & Children Report',
                 f'Generated on {datetime.now().strftime("%d %B %Y, %I:%M %p")}  |  Staff with Assigned Children',
                 DANGER)

    for center in centers:
        cursor.execute("""
            SELECT s.staff_name, s.staff_email, s.phone_number, s.role
            FROM staff s
            WHERE s.center_id = %s AND s.is_active = TRUE
            ORDER BY s.staff_name
        """, (center['center_id'],))
        staff_list = cursor.fetchall()

        cursor.execute("""
            SELECT child_name, gender, plan_type
            FROM children
            WHERE center_id = %s AND is_active = TRUE
            ORDER BY child_name
        """, (center['center_id'],))
        children = cursor.fetchall()

        build_section_header(elements,
                              f"  Center: {center['center_name']}  |  {len(staff_list)} Staff  |  {len(children)} Children",
                              DANGER)
        elements.append(Spacer(1, 4))

        if staff_list:
            elements.append(Paragraph('Staff Members:', ParagraphStyle('sh2', fontSize=9, fontName='Helvetica-Bold',
                                                                         textColor=DANGER, spaceBefore=4, spaceAfter=3)))
            data = [['Staff Name', 'Email', 'Phone', 'Role']]
            for s in staff_list:
                data.append([s['staff_name'], s['staff_email'], s['phone_number'] or '-', s['role'] or '-'])
            t = Table(data, colWidths=[1.5*inch, 2.0*inch, 1.1*inch, 1.0*inch])
            style_table(t, DANGER, colors.HexColor('#fdecea'))
            elements.append(t)
            elements.append(Spacer(1, 6))

        if children:
            elements.append(Paragraph('Children in this Center:', ParagraphStyle('sh3', fontSize=9, fontName='Helvetica-Bold',
                                                                                   textColor=DANGER, spaceBefore=4, spaceAfter=3)))
            data = [['Child Name', 'Gender', 'Plan Type']]
            for c in children:
                data.append([c['child_name'], c['gender'] or '-', c['plan_type'] or '-'])
            t = Table(data, colWidths=[2.5*inch, 1.5*inch, 1.6*inch])
            style_table(t, colors.HexColor('#c0392b'), colors.HexColor('#fdecea'))
            elements.append(t)
        else:
            elements.append(Paragraph('No children in this center.',
                                       ParagraphStyle('na', fontSize=9, textColor=colors.grey, leftIndent=8)))

        elements.append(Spacer(1, 14))

    doc.build(elements)
    return buffer