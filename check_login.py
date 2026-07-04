from app import mysql, app
import MySQLdb.cursors

with app.app_context():
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    print("=== STAFF TABLE ===")
    cursor.execute("SELECT staff_id, staff_name, staff_email, password, is_active FROM staff")
    staff_list = cursor.fetchall()
    for s in staff_list:
        print(f"ID: {s['staff_id']} | Name: {s['staff_name']} | Email: {s['staff_email']} | Active: {s['is_active']} | Pass starts: {s['password'][:20]}")
    
    print("\n=== PARENT TABLE ===")
    cursor.execute("SELECT parent_id, parent_name, parent_email, password, is_active FROM parent")
    parent_list = cursor.fetchall()
    for p in parent_list:
        print(f"ID: {p['parent_id']} | Name: {p['parent_name']} | Email: {p['parent_email']} | Active: {p['is_active']} | Pass starts: {p['password'][:20]}")
    
    cursor.close()