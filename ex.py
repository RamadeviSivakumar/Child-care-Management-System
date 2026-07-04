
from werkzeug.security import generate_password_hash
import MySQLdb
import MySQLdb.cursors

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'passwd': 'ramadevi',
    'db': 'childrencare_db',
    'cursorclass': MySQLdb.cursors.DictCursor
}

def reset_passwords():
    """Reset all passwords with proper hashing"""
    
    try:
        conn = MySQLdb.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        print("\n" + "="*60)
        print("RESETTING PASSWORD HASHES")
        print("="*60)
        
        # Generate proper hashes using werkzeug
        admin_hash = generate_password_hash('admin123', method='scrypt')
        staff_hash = generate_password_hash('staff123', method='scrypt')
        parent_hash = generate_password_hash('parent123', method='scrypt')
        
        print(f"\nGenerated hashes:")
        print(f"Admin hash: {admin_hash[:50]}...")
        print(f"Staff hash: {staff_hash[:50]}...")
        print(f"Parent hash: {parent_hash[:50]}...")
        
        # Update admin
        cursor.execute('UPDATE admin SET password = %s', (admin_hash,))
        admin_count = cursor.rowcount
        print(f"\n✓ Updated {admin_count} admin record(s)")
        
        # Update staff
        cursor.execute('UPDATE staff SET password = %s', (staff_hash,))
        staff_count = cursor.rowcount
        print(f"✓ Updated {staff_count} staff record(s)")
        
        # Update parent
        cursor.execute('UPDATE parent SET password = %s', (parent_hash,))
        parent_count = cursor.rowcount
        print(f"✓ Updated {parent_count} parent record(s)")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print("\n" + "="*60)
        print("SUCCESS! All passwords reset")
        print("="*60)
        print("\nDefault credentials:")
        print("Admin:  admin@childcare.com / admin123")
        print("Staff:  anitha@childcare.com / staff123")
        print("Parent: venkatesh@email.com / parent123")
        print("\nYou can now login with these credentials!")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    reset_passwords()