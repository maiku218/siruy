"""
Run this script to reset admin to default credentials if you can't login.
Usage: python reset_admin.py
"""
import pymysql
from werkzeug.security import generate_password_hash
from cryptography.fernet import Fernet

# Must match main.py
ENCRYPTION_KEY = b'K7C1YlqJ2g0fOZcB0T1eNQhIhUJ7kY0k8Jw2pQqIu0I='
fernet = Fernet(ENCRYPTION_KEY)

def encrypt(text):
    return fernet.encrypt(str(text).encode()).decode()

conn = pymysql.connect(
    host='localhost',
    user='root',
    password='',
    database='flask_secure_system'
)

try:
    with conn.cursor() as cur:
        cur.execute("DELETE FROM admins")
        cur.execute(
            "INSERT INTO admins (username, password) VALUES (%s, %s)",
            (encrypt('admin'), generate_password_hash('admin123'))
        )
    conn.commit()
    print("OK: Admin reset. Login with: admin / admin123")
except Exception as e:
    print("Error:", e)
    if "No module named 'pymysql'" in str(e):
        print("Run: pip install pymysql")
finally:
    conn.close()
