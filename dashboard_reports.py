"""
Dashboard Reports Generator for Childcare Management System
Generates PDF and DOCX reports for Parent, Staff, and Admin dashboards
"""

import io
import os
from datetime import datetime
from decimal import Decimal
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ============================================================
# COLOR SCHEME
# ============================================================
PRIMARY = colors.HexColor('#4e73df')
SUCCESS = colors.HexColor('#1cc88a')
INFO = colors.HexColor('#36b9cc')
WARNING = colors.HexColor('#f6c23e')
DANGER = colors.HexColor('#e74a3b')
DARK = colors.HexColor('#2c3e50')
LIGHT_BLUE = colors.HexColor('#eaf0fb')
LIGHT_GREEN = colors.HexColor('#eafaf1')
LIGHT_GRAY = colors.HexColor('#f8f9fc')
WHITE = colors.white

# ============================================================
# 1. PARENT DASHBOARD REPORT
# ============================================================

def generate_parent_pdf_report(parent_data, cursor):
    """
    Generate Parent Dashboard PDF Report
    Shows fees and children information
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                           leftMargin=0.6*inch, rightMargin=0.6*inch,
                           topMargin=0.6*inch, bottomMargin=0.6*inch)
    elements = []
    styles = getSampleStyleSheet()

    # Header
    header_data = [[Paragraph(f'<font color="white"><b>Parent Dashboard Report</b></font>',
                              ParagraphStyle('h', fontSize=18, alignment=TA_CENTER, fontName='Helvetica-Bold'))]]
    header_table = Table(header_data, colWidths=[7.2*inch])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), PRIMARY),
        ('TOPPADDING', (0,0), (-1,-1), 16),
        ('BOTTOMPADDING', (0,0), (-1,-1), 16),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 12))

    # Parent Info
    parent_info_data = [
        ['Parent Name:', parent_data['parent_name']],
        ['Email:', parent_data['parent_email']],
        ['Phone:', parent_data['phone_number']],
        ['Center:', parent_data['center_name']]
    ]
    parent_table = Table(parent_info_data, colWidths=[2.0*inch, 5.2*inch])
    parent_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), LIGHT_BLUE),
        ('GRID', (0,0), (-1,-1), 0.4, colors.grey),
        ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 9),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(parent_table)
    elements.append(Spacer(1, 12))

    # Children Section
    elements.append(Paragraph(f'<b>Children ({len(parent_data["children"])})</b>',
                             ParagraphStyle('sh', fontSize=12, textColor=PRIMARY, fontName='Helvetica-Bold')))
    elements.append(Spacer(1, 6))

    if parent_data['children']:
        child_data = [['Child Name', 'DOB', 'Gender', 'Plan Type']]
        for child in parent_data['children']:
            child_data.append([
                child['child_name'],
                str(child['dob']),
                child['gender'] or '-',
                child['plan_type'] or '-'
            ])
        child_table = Table(child_data, colWidths=[1.8*inch, 1.5*inch, 1.0*inch, 2.0*inch])
        child_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), SUCCESS),
            ('TEXTCOLOR', (0,0), (-1,0), WHITE),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 9),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('GRID', (0,0), (-1,-1), 0.4, colors.grey),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [WHITE, LIGHT_GREEN]),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ]))
        elements.append(child_table)
    else:
        elements.append(Paragraph('No children assigned', ParagraphStyle('na', fontSize=9, textColor=colors.grey)))

    elements.append(Spacer(1, 12))

    # Fees Section
    elements.append(Paragraph(f'<b>Fees & Payment Status ({len(parent_data["fees"])})</b>',
                             ParagraphStyle('sh', fontSize=12, textColor=WARNING, fontName='Helvetica-Bold')))
    elements.append(Spacer(1, 6))

    if parent_data['fees']:
        fee_data = [['Child', 'Month', 'Total', 'Paid', 'Balance', 'Status']]
        for fee in parent_data['fees']:
            fee_data.append([
                fee['child_name'],
                f"{fee['fee_month']} {fee['fee_year']}",
                f"₹{fee['total_amount']:,.0f}",
                f"₹{fee['amount_paid']:,.0f}",
                f"₹{fee['balance_due']:,.0f}",
                fee['status'] or '-'
            ])
        fee_table = Table(fee_data, colWidths=[1.2*inch, 1.0*inch, 1.0*inch, 1.0*inch, 1.0*inch, 0.9*inch])
        fee_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), WARNING),
            ('TEXTCOLOR', (0,0), (-1,0), DARK),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 8),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('GRID', (0,0), (-1,-1), 0.4, colors.grey),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [WHITE, colors.HexColor('#fffde7')]),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ]))
        elements.append(fee_table)
    else:
        elements.append(Paragraph('No fee records', ParagraphStyle('na', fontSize=9, textColor=colors.grey)))

    elements.append(Spacer(1, 12))

    # Fee Summary
    total_amount = sum(float(f['total_amount']) for f in parent_data['fees'])
    total_paid = sum(float(f['amount_paid']) for f in parent_data['fees'])
    total_balance = sum(float(f['balance_due']) for f in parent_data['fees'])

    elements.append(Paragraph('<b>Fee Summary</b>',
                             ParagraphStyle('sh', fontSize=11, textColor=WARNING, fontName='Helvetica-Bold')))
    elements.append(Spacer(1, 6))

    summary_data = [
        ['Total Amount Due', f'₹{total_amount:,.2f}'],
        ['Total Paid', f'₹{total_paid:,.2f}'],
        ['Total Balance', f'₹{total_balance:,.2f}']
    ]
    summary_table = Table(summary_data, colWidths=[3.0*inch, 4.2*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), LIGHT_GRAY),
        ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
        ('ALIGN', (1,0), (1,-1), 'RIGHT'),
        ('GRID', (0,0), (-1,-1), 0.4, colors.grey),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    elements.append(summary_table)

    # Footer
    elements.append(Spacer(1, 12))
    footer_style = ParagraphStyle('footer', fontSize=8, textColor=colors.grey, alignment=TA_CENTER)
    elements.append(Paragraph(f'Generated on {datetime.now().strftime("%d %B %Y, %I:%M %p")}', footer_style))

    doc.build(elements)
    return buffer


def generate_parent_docx_report(parent_data):
    """Generate Parent Dashboard DOCX Report"""
    doc = Document()
    
    # Set default font
    style = doc.styles['Normal']
    style.font.name = 'Arial'
    style.font.size = Pt(11)

    # Title
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title.add_run('Parent Dashboard Report')
    title_run.font.size = Pt(20)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(78, 115, 223)

    # Subtitle
    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_run = subtitle.add_run(f'Generated on: {datetime.now().strftime("%d %B %Y, %I:%M %p")}')
    subtitle_run.font.size = Pt(10)
    subtitle_run.font.italic = True
    subtitle_run.font.color.rgb = RGBColor(102, 102, 102)

    doc.add_paragraph()

    # Parent Information
    doc.add_heading('Parent Information', level=2)
    info_table = doc.add_table(rows=4, cols=2)
    info_table.style = 'Light Grid Accent 1'
    
    info_rows = [
        ('Parent Name:', parent_data['parent_name']),
        ('Email:', parent_data['parent_email']),
        ('Phone:', parent_data['phone_number']),
        ('Center:', parent_data['center_name'])
    ]
    
    for i, (label, value) in enumerate(info_rows):
        info_table.rows[i].cells[0].text = label
        info_table.rows[i].cells[1].text = str(value)
        # Make label bold
        info_table.rows[i].cells[0].paragraphs[0].runs[0].font.bold = True

    doc.add_paragraph()

    # Children Section
    doc.add_heading(f'Children ({len(parent_data["children"])})', level=2)
    
    if parent_data['children']:
        children_table = doc.add_table(rows=len(parent_data['children']) + 1, cols=4)
        children_table.style = 'Light Grid Accent 1'
        
        # Header
        headers = ['Child Name', 'Date of Birth', 'Gender', 'Plan Type']
        for i, header in enumerate(headers):
            children_table.rows[0].cells[i].text = header
            children_table.rows[0].cells[i].paragraphs[0].runs[0].font.bold = True
        
        # Data
        for i, child in enumerate(parent_data['children'], 1):
            children_table.rows[i].cells[0].text = child['child_name']
            children_table.rows[i].cells[1].text = str(child['dob'])
            children_table.rows[i].cells[2].text = child['gender'] or '-'
            children_table.rows[i].cells[3].text = child['plan_type'] or '-'
    else:
        doc.add_paragraph('No children assigned', style='List Bullet')

    doc.add_paragraph()

    # Fees Section
    doc.add_heading(f'Fees & Payment Status ({len(parent_data["fees"])})', level=2)
    
    if parent_data['fees']:
        fees_table = doc.add_table(rows=len(parent_data['fees']) + 1, cols=6)
        fees_table.style = 'Light Grid Accent 1'
        
        # Header
        headers = ['Child', 'Month', 'Total', 'Paid', 'Balance', 'Status']
        for i, header in enumerate(headers):
            fees_table.rows[0].cells[i].text = header
            fees_table.rows[0].cells[i].paragraphs[0].runs[0].font.bold = True
        
        # Data
        for i, fee in enumerate(parent_data['fees'], 1):
            fees_table.rows[i].cells[0].text = fee['child_name']
            fees_table.rows[i].cells[1].text = f"{fee['fee_month']} {fee['fee_year']}"
            fees_table.rows[i].cells[2].text = f"₹{float(fee['total_amount']):,.2f}"
            fees_table.rows[i].cells[3].text = f"₹{float(fee['amount_paid']):,.2f}"
            fees_table.rows[i].cells[4].text = f"₹{float(fee['balance_due']):,.2f}"
            fees_table.rows[i].cells[5].text = fee['status'] or '-'
    else:
        doc.add_paragraph('No fee records', style='List Bullet')

    doc.add_paragraph()

    # Fee Summary
    doc.add_heading('Fee Summary', level=2)
    total_amount = sum(float(f['total_amount']) for f in parent_data['fees'])
    total_paid = sum(float(f['amount_paid']) for f in parent_data['fees'])
    total_balance = sum(float(f['balance_due']) for f in parent_data['fees'])

    summary_table = doc.add_table(rows=4, cols=2)
    summary_table.style = 'Light Grid Accent 1'
    
    summary_rows = [
        ('Total Amount Due:', f'₹{total_amount:,.2f}'),
        ('Total Paid:', f'₹{total_paid:,.2f}'),
        ('Total Balance:', f'₹{total_balance:,.2f}')
    ]
    
    for i, (label, value) in enumerate(summary_rows, 1):
        summary_table.rows[i].cells[0].text = label
        summary_table.rows[i].cells[1].text = value
        summary_table.rows[i].cells[0].paragraphs[0].runs[0].font.bold = True

    return doc


# ============================================================
# 2. STAFF DASHBOARD REPORT
# ============================================================

def generate_staff_pdf_report(staff_data, cursor):
    """Generate Staff Dashboard PDF Report"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                           leftMargin=0.6*inch, rightMargin=0.6*inch,
                           topMargin=0.6*inch, bottomMargin=0.6*inch)
    elements = []

    # Header
    header_data = [[Paragraph(f'<font color="white"><b>Staff Dashboard Report</b></font>',
                              ParagraphStyle('h', fontSize=18, alignment=TA_CENTER, fontName='Helvetica-Bold'))]]
    header_table = Table(header_data, colWidths=[7.2*inch])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), SUCCESS),
        ('TOPPADDING', (0,0), (-1,-1), 16),
        ('BOTTOMPADDING', (0,0), (-1,-1), 16),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 12))

    # Staff Info
    staff_info_data = [
        ['Staff Name:', staff_data['staff_name']],
        ['Email:', staff_data['staff_email']],
        ['Role:', staff_data['role']],
        ['Center:', staff_data['center_name']]
    ]
    staff_table = Table(staff_info_data, colWidths=[2.0*inch, 5.2*inch])
    staff_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), LIGHT_GREEN),
        ('GRID', (0,0), (-1,-1), 0.4, colors.grey),
        ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 9),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(staff_table)
    elements.append(Spacer(1, 12))

    # Children Section
    elements.append(Paragraph(f'<b>Children in Center ({len(staff_data["children"])})</b>',
                             ParagraphStyle('sh', fontSize=12, textColor=SUCCESS, fontName='Helvetica-Bold')))
    elements.append(Spacer(1, 6))

    if staff_data['children']:
        child_data = [['Child Name', 'Parent', 'DOB', 'Gender', 'Plan Type']]
        for child in staff_data['children']:
            child_data.append([
                child['child_name'],
                child['parent_name'],
                str(child['dob']),
                child['gender'] or '-',
                child['plan_type'] or '-'
            ])
        child_table = Table(child_data, colWidths=[1.5*inch, 1.5*inch, 1.2*inch, 0.9*inch, 1.1*inch])
        child_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), SUCCESS),
            ('TEXTCOLOR', (0,0), (-1,0), WHITE),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 8),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('GRID', (0,0), (-1,-1), 0.4, colors.grey),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [WHITE, LIGHT_GREEN]),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ]))
        elements.append(child_table)
    else:
        elements.append(Paragraph('No children assigned', ParagraphStyle('na', fontSize=9, textColor=colors.grey)))

    elements.append(Spacer(1, 12))

    # Statistics
    elements.append(Paragraph('<b>Quick Statistics</b>',
                             ParagraphStyle('sh', fontSize=12, textColor=INFO, fontName='Helvetica-Bold')))
    elements.append(Spacer(1, 6))

    stats_data = [
        ['Total Children:', str(len(staff_data['children']))],
        ['Center Location:', staff_data.get('location', 'N/A')]
    ]
    stats_table = Table(stats_data, colWidths=[3.0*inch, 4.2*inch])
    stats_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#e8f8fd')),
        ('GRID', (0,0), (-1,-1), 0.4, colors.grey),
        ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 9),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(stats_table)

    # Footer
    elements.append(Spacer(1, 12))
    footer_style = ParagraphStyle('footer', fontSize=8, textColor=colors.grey, alignment=TA_CENTER)
    elements.append(Paragraph(f'Generated on {datetime.now().strftime("%d %B %Y, %I:%M %p")}', footer_style))

    doc.build(elements)
    return buffer


def generate_staff_docx_report(staff_data):
    """Generate Staff Dashboard DOCX Report"""
    doc = Document()
    
    style = doc.styles['Normal']
    style.font.name = 'Arial'
    style.font.size = Pt(11)

    # Title
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title.add_run('Staff Dashboard Report')
    title_run.font.size = Pt(20)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(28, 200, 138)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_run = subtitle.add_run(f'Generated on: {datetime.now().strftime("%d %B %Y, %I:%M %p")}')
    subtitle_run.font.size = Pt(10)
    subtitle_run.font.italic = True
    subtitle_run.font.color.rgb = RGBColor(102, 102, 102)

    doc.add_paragraph()

    # Staff Information
    doc.add_heading('Staff Information', level=2)
    info_table = doc.add_table(rows=4, cols=2)
    info_table.style = 'Light Grid Accent 1'
    
    info_rows = [
        ('Staff Name:', staff_data['staff_name']),
        ('Email:', staff_data['staff_email']),
        ('Role:', staff_data['role']),
        ('Center:', staff_data['center_name'])
    ]
    
    for i, (label, value) in enumerate(info_rows):
        info_table.rows[i].cells[0].text = label
        info_table.rows[i].cells[1].text = str(value)
        info_table.rows[i].cells[0].paragraphs[0].runs[0].font.bold = True

    doc.add_paragraph()

    # Children Section
    doc.add_heading(f'Children in Center ({len(staff_data["children"])})', level=2)
    
    if staff_data['children']:
        children_table = doc.add_table(rows=len(staff_data['children']) + 1, cols=5)
        children_table.style = 'Light Grid Accent 1'
        
        headers = ['Child Name', 'Parent Name', 'DOB', 'Gender', 'Plan Type']
        for i, header in enumerate(headers):
            children_table.rows[0].cells[i].text = header
            children_table.rows[0].cells[i].paragraphs[0].runs[0].font.bold = True
        
        for i, child in enumerate(staff_data['children'], 1):
            children_table.rows[i].cells[0].text = child['child_name']
            children_table.rows[i].cells[1].text = child['parent_name']
            children_table.rows[i].cells[2].text = str(child['dob'])
            children_table.rows[i].cells[3].text = child['gender'] or '-'
            children_table.rows[i].cells[4].text = child['plan_type'] or '-'
    else:
        doc.add_paragraph('No children assigned', style='List Bullet')

    doc.add_paragraph()

    # Statistics
    doc.add_heading('Quick Statistics', level=2)
    stats_table = doc.add_table(rows=3, cols=2)
    stats_table.style = 'Light Grid Accent 1'
    
    stats_table.rows[0].cells[0].text = 'Metric'
    stats_table.rows[0].cells[1].text = 'Value'
    stats_table.rows[0].cells[0].paragraphs[0].runs[0].font.bold = True
    stats_table.rows[0].cells[1].paragraphs[0].runs[0].font.bold = True
    
    stats_table.rows[1].cells[0].text = 'Total Children in Center'
    stats_table.rows[1].cells[1].text = str(len(staff_data['children']))
    
    stats_table.rows[2].cells[0].text = 'Center Location'
    stats_table.rows[2].cells[1].text = staff_data.get('location', 'N/A')

    return doc


# ============================================================
# 3. ADMIN DASHBOARD REPORT
# ============================================================

def generate_admin_pdf_report(admin_data, cursor):
    """Generate Admin Complete PDF Report"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                           leftMargin=0.5*inch, rightMargin=0.5*inch,
                           topMargin=0.5*inch, bottomMargin=0.5*inch)
    elements = []

    # Header
    header_data = [[Paragraph(f'<font color="white"><b>Admin Dashboard - Complete Report</b></font>',
                              ParagraphStyle('h', fontSize=16, alignment=TA_CENTER, fontName='Helvetica-Bold'))]]
    header_table = Table(header_data, colWidths=[7.5*inch])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), DANGER),
        ('TOPPADDING', (0,0), (-1,-1), 12),
        ('BOTTOMPADDING', (0,0), (-1,-1), 12),
    ]))
    elements.append(header_table)

    subtitle = Paragraph(f'System Overview - {datetime.now().strftime("%d %B %Y")}',
                        ParagraphStyle('s', fontSize=9, textColor=colors.grey, alignment=TA_CENTER))
    elements.append(subtitle)
    elements.append(Spacer(1, 10))

    # KEY STATISTICS
    elements.append(Paragraph('<b>1. KEY STATISTICS</b>',
                             ParagraphStyle('sh', fontSize=11, textColor=DANGER, fontName='Helvetica-Bold')))
    elements.append(Spacer(1, 6))

    stats_data = [['Metric', 'Count']]
    stats_data.append(['Total Centers', str(admin_data['total_centers'])])
    stats_data.append(['Total Staff', str(admin_data['total_staff'])])
    stats_data.append(['Total Parents', str(admin_data['total_parents'])])
    stats_data.append(['Total Children', str(admin_data['total_children'])])
    stats_data.append(['Total Fee Records', str(admin_data['total_fees'])])

    stats_table = Table(stats_data, colWidths=[3.75*inch, 3.75*inch])
    stats_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), DANGER),
        ('TEXTCOLOR', (0,0), (-1,0), WHITE),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 8),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('GRID', (0,0), (-1,-1), 0.3, colors.grey),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [WHITE, LIGHT_GRAY]),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
    ]))
    elements.append(stats_table)
    elements.append(Spacer(1, 10))

    # CENTERS
    elements.append(Paragraph('<b>2. CENTERS OVERVIEW</b>',
                             ParagraphStyle('sh', fontSize=11, textColor=DANGER, fontName='Helvetica-Bold')))
    elements.append(Spacer(1, 6))

    centers_data = [['Center ID', 'Center Name', 'Location', 'Capacity']]
    for center in admin_data['centers']:
        centers_data.append([
            center['center_id'],
            center['center_name'],
            center['location'],
            str(center.get('capacity', 'N/A'))
        ])

    centers_table = Table(centers_data, colWidths=[1.5*inch, 2.5*inch, 1.5*inch, 1.5*inch])
    _style_table(centers_table, DANGER)
    elements.append(centers_table)
    elements.append(Spacer(1, 10))

    # STAFF
    elements.append(Paragraph('<b>3. STAFF MANAGEMENT</b>',
                             ParagraphStyle('sh', fontSize=11, textColor=DANGER, fontName='Helvetica-Bold')))
    elements.append(Spacer(1, 6))

    staff_data = [['Staff ID', 'Name', 'Email', 'Role', 'Center']]
    for staff in admin_data['staff']:
        staff_data.append([
            str(staff['staff_id']),
            staff['staff_name'],
            staff['staff_email'][:20] + '...' if len(staff['staff_email']) > 20 else staff['staff_email'],
            staff['role'],
            staff['center_name']
        ])

    staff_table = Table(staff_data, colWidths=[1.0*inch, 1.2*inch, 1.5*inch, 1.0*inch, 1.8*inch])
    _style_table(staff_table, DANGER)
    elements.append(staff_table)
    elements.append(Spacer(1, 10))

    # PARENTS
    elements.append(Paragraph('<b>4. PARENTS MANAGEMENT</b>',
                             ParagraphStyle('sh', fontSize=11, textColor=DANGER, fontName='Helvetica-Bold')))
    elements.append(Spacer(1, 6))

    parents_data = [['Parent ID', 'Name', 'Email', 'Phone', 'Children']]
    for parent in admin_data['parents']:
        parents_data.append([
            str(parent['parent_id']),
            parent['parent_name'],
            parent['parent_email'][:18] + '...' if len(parent['parent_email']) > 18 else parent['parent_email'],
            parent['phone_number'][:12] if parent.get('phone_number') else 'N/A',
            str(parent.get('child_count', 0))
        ])

    parents_table = Table(parents_data, colWidths=[1.0*inch, 1.2*inch, 1.4*inch, 1.2*inch, 1.7*inch])
    _style_table(parents_table, DANGER)
    elements.append(parents_table)
    elements.append(PageBreak())

    # CHILDREN
    elements.append(Paragraph('<b>5. CHILDREN MANAGEMENT</b>',
                             ParagraphStyle('sh', fontSize=11, textColor=DANGER, fontName='Helvetica-Bold')))
    elements.append(Spacer(1, 6))

    children_data = [['Child ID', 'Name', 'Parent', 'DOB', 'Plan', 'Center']]
    for child in admin_data['children']:
        children_data.append([
            str(child['child_id']),
            child['child_name'],
            child['parent_name'],
            str(child['dob']),
            child['plan_type'][:10] if child.get('plan_type') else '-',
            child['center_name']
        ])

    children_table = Table(children_data, colWidths=[0.8*inch, 1.0*inch, 1.0*inch, 1.0*inch, 1.2*inch, 1.5*inch])
    _style_table(children_table, DANGER)
    elements.append(children_table)
    elements.append(Spacer(1, 10))

    # FINANCIAL SUMMARY
    elements.append(Paragraph('<b>6. FINANCIAL SUMMARY</b>',
                             ParagraphStyle('sh', fontSize=11, textColor=DANGER, fontName='Helvetica-Bold')))
    elements.append(Spacer(1, 6))

    financial_data = [
        ['Total Amount Due', f"₹{admin_data['total_amount']:,.2f}"],
        ['Total Paid', f"₹{admin_data['total_paid']:,.2f}"],
        ['Total Balance', f"₹{admin_data['total_balance']:,.2f}"],
        ['Payment Percentage', f"{admin_data['payment_percentage']:.2f}%"]
    ]
    financial_table = Table(financial_data, colWidths=[3.75*inch, 3.75*inch])
    financial_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#fdecea')),
        ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 9),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('GRID', (0,0), (-1,-1), 0.3, colors.grey),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(financial_table)

    # Footer
    elements.append(Spacer(1, 10))
    footer_style = ParagraphStyle('footer', fontSize=7, textColor=colors.grey, alignment=TA_CENTER)
    elements.append(Paragraph(f'Generated on {datetime.now().strftime("%d %B %Y, %I:%M %p")} | Childcare Management System', footer_style))

    doc.build(elements)
    return buffer


def _style_table(table, header_color):
    """Helper function to style tables"""
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), header_color),
        ('TEXTCOLOR', (0,0), (-1,0), WHITE),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 7),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('GRID', (0,0), (-1,-1), 0.3, colors.grey),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [WHITE, LIGHT_GRAY]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))


def generate_admin_docx_report(admin_data):
    """Generate Admin Complete DOCX Report"""
    doc = Document()
    
    style = doc.styles['Normal']
    style.font.name = 'Arial'
    style.font.size = Pt(10)

    # Title
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title.add_run('Admin Dashboard - Complete Report')
    title_run.font.size = Pt(20)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(231, 74, 59)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_run = subtitle.add_run(f'System Overview - {datetime.now().strftime("%d %B %Y, %I:%M %p")}')
    subtitle_run.font.size = Pt(10)
    subtitle_run.font.italic = True
    subtitle_run.font.color.rgb = RGBColor(102, 102, 102)

    doc.add_paragraph()

    # Key Statistics
    doc.add_heading('1. Key Statistics', level=2)
    stats_table = doc.add_table(rows=6, cols=2)
    stats_table.style = 'Light Grid Accent 1'
    
    stats_rows = [
        ('Total Centers', str(admin_data['total_centers'])),
        ('Total Staff', str(admin_data['total_staff'])),
        ('Total Parents', str(admin_data['total_parents'])),
        ('Total Children', str(admin_data['total_children'])),
        ('Total Fee Records', str(admin_data['total_fees']))
    ]
    
    for i, (label, value) in enumerate(stats_rows, 1):
        stats_table.rows[i].cells[0].text = label
        stats_table.rows[i].cells[1].text = value
        stats_table.rows[i].cells[0].paragraphs[0].runs[0].font.bold = True

    doc.add_paragraph()

    # Centers
    doc.add_heading('2. Centers Overview', level=2)
    centers_table = doc.add_table(rows=len(admin_data['centers']) + 1, cols=4)
    centers_table.style = 'Light Grid Accent 1'
    
    headers = ['Center ID', 'Center Name', 'Location', 'Capacity']
    for i, header in enumerate(headers):
        centers_table.rows[0].cells[i].text = header
        centers_table.rows[0].cells[i].paragraphs[0].runs[0].font.bold = True
    
    for i, center in enumerate(admin_data['centers'], 1):
        centers_table.rows[i].cells[0].text = center['center_id']
        centers_table.rows[i].cells[1].text = center['center_name']
        centers_table.rows[i].cells[2].text = center['location']
        centers_table.rows[i].cells[3].text = str(center.get('capacity', 'N/A'))

    doc.add_paragraph()

    # Financial Summary
    doc.add_heading('3. Financial Summary', level=2)
    financial_table = doc.add_table(rows=5, cols=2)
    financial_table.style = 'Light Grid Accent 1'
    
    financial_rows = [
        ('Total Amount Due', f"₹{admin_data['total_amount']:,.2f}"),
        ('Total Paid', f"₹{admin_data['total_paid']:,.2f}"),
        ('Total Balance', f"₹{admin_data['total_balance']:,.2f}"),
        ('Payment Percentage', f"{admin_data['payment_percentage']:.2f}%")
    ]
    
    for i, (label, value) in enumerate(financial_rows, 1):
        financial_table.rows[i].cells[0].text = label
        financial_table.rows[i].cells[1].text = value
        financial_table.rows[i].cells[0].paragraphs[0].runs[0].font.bold = True

    return doc