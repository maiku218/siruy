import re
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
from cryptography.fernet import Fernet
import html

app = Flask(__name__)
app.secret_key = "secure_system_key"

# =====================
# MYSQL CONFIG
# =====================
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'flask_secure_system'
mysql = MySQL(app)

# =====================
# ENCRYPTION & UTILITIES
# =====================
ENCRYPTION_KEY = b'K7C1YlqJ2g0fOZcB0T1eNQhIhUJ7kY0k8Jw2pQqIu0I='
fernet = Fernet(ENCRYPTION_KEY)

def encrypt(text):
    if not text:
        return None
    return fernet.encrypt(str(text).encode()).decode()

def decrypt(text):
    if not text:
        return None
    try:
        return fernet.decrypt(str(text).encode()).decode()
    except Exception:
        return str(text)

def sanitize(data):
    """Sanitize input for safe display and storage."""
    if data is None:
        return ""
    return html.escape(str(data).strip())

def validate_password(password):
    """Password: min 8 chars, alphanumeric only."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.match(r'^[a-zA-Z0-9]+$', password):
        return False, "Password must contain only letters and numbers (alphanumeric)."
    return True, ""

def email_exists(cur, email_enc, exclude_id=None):
    """Check if email already exists (for users)."""
    if exclude_id:
        cur.execute("SELECT id FROM users WHERE email=%s AND id!=%s", (email_enc, exclude_id))
    else:
        cur.execute("SELECT id FROM users WHERE email=%s", (email_enc,))
    return cur.fetchone() is not None

# =====================
# ADMIN LOGIN
# =====================
@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username_input = sanitize(request.form.get('username', ''))
        password_input = request.form.get('password', '')

        if not username_input or not password_input:
            flash("Username and password required.", "danger")
            return render_template("admin_login.html")

        cur = mysql.connection.cursor()
        cur.execute("SELECT id, username, password FROM admins")
        admins = cur.fetchall()
        cur.close()

        for admin in admins:
            admin_id, db_username, db_password = admin
            # Try decrypted username and raw value (supports encrypted + plain in DB)
            decrypted = decrypt(db_username) if db_username else None
            ok_username = (
                (decrypted and str(decrypted).strip() == username_input.strip()) or
                (db_username and str(db_username).strip() == username_input.strip())
            )
            if ok_username:
                # Prefer hashed passwords, but allow legacy plain text default
                if check_password_hash(db_password, password_input) or db_password == password_input:
                    session['admin'] = admin_id
                    flash("Admin Logged In", "success")
                    return redirect(url_for('admin_dashboard'))

        flash("Invalid Admin Credentials", "danger")
    return render_template("admin_login.html")

# =====================
# USER LOGIN
# =====================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email_input = sanitize(request.form.get('email', ''))
        password_input = request.form.get('password', '')

        if not email_input or not password_input:
            flash("Email and password required.", "danger")
            return render_template("user_login.html")

        cur = mysql.connection.cursor()
        cur.execute("SELECT id, email, password FROM users")
        users = cur.fetchall()
        cur.close()

        for u in users:
            if decrypt(u[1]) == email_input:
                if check_password_hash(u[2], password_input):
                    session['user'] = u[0]
                    flash("Logged in successfully.", "success")
                    return redirect(url_for('user_dashboard'))
                break

        flash("Invalid credentials.", "danger")
    return render_template("user_login.html")

# =====================
# USER REGISTRATION
# =====================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = sanitize(request.form.get('name', ''))
        email = sanitize(request.form.get('email', ''))
        pwd = request.form.get('password', '')

        if not name or not email or not pwd:
            flash("All fields required.", "danger")
            return render_template("user_register.html")

        ok, msg = validate_password(pwd)
        if not ok:
            flash(msg, "danger")
            return render_template("user_register.html")

        cur = mysql.connection.cursor()
        email_enc = encrypt(email)
        if email_exists(cur, email_enc):
            cur.close()
            flash("Email already registered.", "danger")
            return render_template("user_register.html")

        cur.execute(
            "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
            (encrypt(name), email_enc, generate_password_hash(pwd))
        )
        mysql.connection.commit()
        cur.close()
        flash("Registration successful. Please login.", "success")
        return redirect(url_for('login'))
    return render_template("user_register.html")

# =====================
# ADMIN DASHBOARD
# =====================
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    cur = mysql.connection.cursor()
    cur.execute("SELECT id, name, email FROM users")
    users_raw = cur.fetchall()
    users_list = [{'id': u[0], 'name': decrypt(u[1]) if u[1] else '', 'email': decrypt(u[2]) if u[2] else ''} for u in users_raw]

    cur.execute("SELECT username FROM admins WHERE id=%s", (session['admin'],))
    admin_row = cur.fetchone()
    admin_username = decrypt(admin_row[0]) if admin_row else "Admin"

    cur.execute("SELECT id, product_name, price, description FROM products")
    products_raw = cur.fetchall()
    products = [{'id': p[0], 'name': sanitize(p[1]), 'price': p[2], 'description': sanitize(p[3] or '')} for p in products_raw]
    cur.close()

    return render_template("admin_dashboard.html", users=users_list, products=products, admin_username=admin_username)

# =====================
# ADMIN USER CRUD
# =====================
@app.route('/admin/add_user', methods=['POST'])
def admin_add_user():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    name = sanitize(request.form.get('name', ''))
    email = sanitize(request.form.get('email', ''))
    pwd = request.form.get('password', '')

    if not name or not email or not pwd:
        flash("All fields required.", "danger")
        return redirect(url_for('admin_dashboard'))

    ok, msg = validate_password(pwd)
    if not ok:
        flash(msg, "danger")
        return redirect(url_for('admin_dashboard'))

    cur = mysql.connection.cursor()
    email_enc = encrypt(email)
    if email_exists(cur, email_enc):
        cur.close()
        flash("Email already exists.", "danger")
        return redirect(url_for('admin_dashboard'))

    cur.execute(
        "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
        (encrypt(name), email_enc, generate_password_hash(pwd))
    )
    mysql.connection.commit()
    cur.close()
    flash("User added.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/update_user/<int:user_id>', methods=['POST'])
def admin_update_user(user_id):
    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    name = sanitize(request.form.get('name', ''))
    email = sanitize(request.form.get('email', ''))
    new_pwd = request.form.get('password', '').strip()

    if not name or not email:
        flash("Name and email required.", "danger")
        return redirect(url_for('admin_dashboard'))

    cur = mysql.connection.cursor()
    email_enc = encrypt(email)
    if email_exists(cur, email_enc, exclude_id=user_id):
        cur.close()
        flash("Email already in use.", "danger")
        return redirect(url_for('admin_dashboard'))

    if new_pwd:
        ok, msg = validate_password(new_pwd)
        if not ok:
            cur.close()
            flash(msg, "danger")
            return redirect(url_for('admin_dashboard'))
        cur.execute(
            "UPDATE users SET name=%s, email=%s, password=%s WHERE id=%s",
            (encrypt(name), email_enc, generate_password_hash(new_pwd), user_id)
        )
    else:
        cur.execute("UPDATE users SET name=%s, email=%s WHERE id=%s", (encrypt(name), email_enc, user_id))
    mysql.connection.commit()
    cur.close()
    flash("User updated.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_user/<int:user_id>')
def admin_delete_user(user_id):
    if 'admin' not in session:
        return redirect(url_for('admin_login'))
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM users WHERE id=%s", (user_id,))
    mysql.connection.commit()
    cur.close()
    flash("User deleted.", "success")
    return redirect(url_for('admin_dashboard'))

# =====================
# ADMIN CREDENTIALS UPDATE
# =====================
@app.route('/admin/change_credentials', methods=['POST'])
def admin_change_credentials():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    new_username = sanitize(request.form.get('new_username', ''))
    old_password = request.form.get('old_password', '')
    new_password = request.form.get('new_password', '')

    if not new_username or not old_password or not new_password:
        flash("All fields required.", "danger")
        return redirect(url_for('admin_dashboard'))

    ok, msg = validate_password(new_password)
    if not ok:
        flash(msg, "danger")
        return redirect(url_for('admin_dashboard'))

    cur = mysql.connection.cursor()
    cur.execute("SELECT username, password FROM admins WHERE id=%s", (session['admin'],))
    row = cur.fetchone()
    cur.close()

    if not row:
        flash("Current password incorrect.", "danger")
        return redirect(url_for('admin_dashboard'))

    db_password = row[1]
    # Accept either a proper hash or a legacy plain-text password (e.g., 'admin123')
    password_ok = check_password_hash(db_password, old_password) or db_password == old_password
    if not password_ok:
        flash("Current password incorrect.", "danger")
        return redirect(url_for('admin_dashboard'))

    cur = mysql.connection.cursor()
    cur.execute(
        "UPDATE admins SET username=%s, password=%s WHERE id=%s",
        (encrypt(new_username), generate_password_hash(new_password), session['admin'])
    )
    mysql.connection.commit()
    cur.close()
    flash("Credentials updated.", "success")
    return redirect(url_for('admin_dashboard'))

# =====================
# ADMIN PRODUCT CRUD
# =====================
@app.route('/admin/add_product', methods=['POST'])
def add_product():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))
    name = sanitize(request.form.get('name', ''))
    price = request.form.get('price')
    desc = sanitize(request.form.get('description', ''))
    if not name or price is None or price == '':
        flash("Name and price required.", "danger")
        return redirect(url_for('admin_dashboard'))
    try:
        price = float(price)
    except ValueError:
        flash("Invalid price.", "danger")
        return redirect(url_for('admin_dashboard'))
    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO products (product_name, price, description) VALUES (%s, %s, %s)", (name, price, desc))
    mysql.connection.commit()
    cur.close()
    flash("Product added.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/update_product/<int:id>', methods=['POST'])
def update_product(id):
    if 'admin' not in session:
        return redirect(url_for('admin_login'))
    name = sanitize(request.form.get('name', ''))
    price = request.form.get('price')
    desc = sanitize(request.form.get('description', ''))
    if not name or price is None or price == '':
        flash("Name and price required.", "danger")
        return redirect(url_for('admin_dashboard'))
    try:
        price = float(price)
    except ValueError:
        flash("Invalid price.", "danger")
        return redirect(url_for('admin_dashboard'))
    cur = mysql.connection.cursor()
    cur.execute("UPDATE products SET product_name=%s, price=%s, description=%s WHERE id=%s", (name, price, desc, id))
    mysql.connection.commit()
    cur.close()
    flash("Product updated.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_product/<int:id>')
def delete_product(id):
    if 'admin' not in session:
        return redirect(url_for('admin_login'))
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM products WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash("Product deleted.", "success")
    return redirect(url_for('admin_dashboard'))

# =====================
# USER DASHBOARD & PRODUCTS
# =====================
@app.route('/dashboard')
def user_dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, product_name, price, description FROM products")
    products_raw = cur.fetchall()
    products = [{'id': p[0], 'name': sanitize(p[1]), 'price': p[2], 'description': sanitize(p[3] or '')} for p in products_raw]
    cur.close()
    return render_template("user_dashboard.html", products=products)

# =====================
# USER PROFILE CRUD
# =====================
@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user' not in session:
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    cur.execute("SELECT id, name, email FROM users WHERE id=%s", (session['user'],))
    row = cur.fetchone()
    cur.close()

    if not row:
        session.pop('user', None)
        return redirect(url_for('login'))

    user_data = {'id': row[0], 'name': decrypt(row[1]) if row[1] else '', 'email': decrypt(row[2]) if row[2] else ''}

    if request.method == 'POST':
        if request.form.get('update_profile'):
            name = sanitize(request.form.get('name', ''))
            email = sanitize(request.form.get('email', ''))
            if not name or not email:
                flash("Name and email required.", "danger")
                return render_template("update_profile.html", user=user_data)
            cur = mysql.connection.cursor()
            email_enc = encrypt(email)
            if email_exists(cur, email_enc, exclude_id=session['user']):
                cur.close()
                flash("Email already in use.", "danger")
                return render_template("update_profile.html", user=user_data)
            cur.execute("UPDATE users SET name=%s, email=%s WHERE id=%s", (encrypt(name), email_enc, session['user']))
            mysql.connection.commit()
            cur.close()
            flash("Profile updated.", "success")
            user_data['name'], user_data['email'] = name, email

        elif request.form.get('change_password'):
            old_pwd = request.form.get('old_password', '')
            new_pwd = request.form.get('new_password', '')

            cur = mysql.connection.cursor()
            cur.execute("SELECT password FROM users WHERE id=%s", (session['user'],))
            r = cur.fetchone()
            cur.close()

            if not r or not check_password_hash(r[0], old_pwd):
                flash("Current password incorrect.", "danger")
                return render_template("update_profile.html", user=user_data)

            ok, msg = validate_password(new_pwd)
            if not ok:
                flash(msg, "danger")
                return render_template("update_profile.html", user=user_data)

            cur = mysql.connection.cursor()
            cur.execute("UPDATE users SET password=%s WHERE id=%s", (generate_password_hash(new_pwd), session['user']))
            mysql.connection.commit()
            cur.close()
            flash("Password changed.", "success")

    return render_template("update_profile.html", user=user_data)

# =====================
# ROUTES
# =====================
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

@app.route('/')
def home():
    return render_template("home.html")

if __name__ == "__main__":
    app.run(debug=True)
