from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
from cryptography.fernet import Fernet
import html

app = Flask(__name__)
app.secret_key = "secretkey"

# =====================
# MYSQL CONFIG
# =====================
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'flask_secure_system'
mysql = MySQL(app)

# =====================
# ENCRYPTION SETUP
# =====================
ENCRYPTION_KEY = b'K7C1YlqJ2g0fOZcB0T1eNQhIhUJ7kY0k8Jw2pQqIu0I='
fernet = Fernet(ENCRYPTION_KEY)

# =====================
# HELPER FUNCTIONS
# =====================
def sanitize(data):
    return html.escape(data.strip())

def valid_password(password):
    return len(password) >= 8

def encrypt(text):
    return fernet.encrypt(text.encode()).decode()

def decrypt(text):
    try:
        return fernet.decrypt(text.encode()).decode()
    except:
        return text  # fallback for plain text

# =====================
# CREATE DEFAULT ADMIN
# =====================
def create_default_admin():
    cur = mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) FROM admins")
    count = cur.fetchone()[0]
    if count == 0:
        # Initially plain text
        cur.execute(
            "INSERT INTO admins(username,password) VALUES(%s,%s)",
            ("admin", "admin123")
        )
        mysql.connection.commit()
        print("Default admin created: admin/admin123 (plain text)")

# =====================
# HOME
# =====================
@app.route('/')
def home():
    return redirect(url_for('login'))

# =====================
# ADMIN LOGIN
# =====================
@app.route('/admin', methods=['GET','POST'])
def admin_login():
    if request.method == 'POST':
        username_input = sanitize(request.form['username'])
        password_input = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM admins")
        admins = cur.fetchall()

        admin = None
        for a in admins:
            db_username = decrypt(a[1])
            if db_username == username_input:
                admin = a
                break

        if admin:
            stored_password = admin[2]
            if stored_password == password_input or check_password_hash(stored_password, password_input):
                session['admin'] = admin[0]
                flash("Logged in successfully")
                return redirect(url_for('admin_dashboard'))

        flash("Invalid login")
    return render_template("admin_login.html")

# =====================
# ADMIN DASHBOARD
# =====================
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    cur = mysql.connection.cursor()

    # Users
    cur.execute("SELECT * FROM users")
    users = cur.fetchall()
    users_display = [(u[0], decrypt(u[1]), decrypt(u[2]), u[3]) for u in users]

    # Admin username
    cur.execute("SELECT username FROM admins WHERE id=%s", (session['admin'],))
    admin_username = decrypt(cur.fetchone()[0])

    # Products
    cur.execute("SELECT * FROM products")
    products = cur.fetchall()

    return render_template("admin_dashboard.html", users=users_display,
                           admin_username=admin_username, products=products)

# =====================
# ADMIN CHANGE USERNAME & PASSWORD
# =====================
@app.route('/admin/change_credentials', methods=['POST'])
def admin_change_credentials():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    new_username = sanitize(request.form['new_username'])
    old_password = request.form['old_password']
    new_password = request.form['new_password']

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM admins WHERE id=%s", (session['admin'],))
    admin = cur.fetchone()
    stored_password = admin[2]

    # Verify old password
    if stored_password != old_password and not check_password_hash(stored_password, old_password):
        flash("Old password incorrect")
        return redirect(url_for('admin_dashboard'))

    # Encrypt username, hash password
    new_username_encrypted = encrypt(new_username)
    new_password_hash = generate_password_hash(new_password)
    cur.execute("UPDATE admins SET username=%s, password=%s WHERE id=%s",
                (new_username_encrypted, new_password_hash, session['admin']))
    mysql.connection.commit()
    flash("Admin credentials updated successfully")
    return redirect(url_for('admin_dashboard'))

# =====================
# ADMIN USER MANAGEMENT
# =====================
@app.route('/admin/update_user/<int:user_id>', methods=['POST'])
def admin_update_user(user_id):
    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    name = sanitize(request.form['name'])
    email = sanitize(request.form['email'])
    password = request.form['password']
    password_hash = generate_password_hash(password)

    cur = mysql.connection.cursor()
    cur.execute("UPDATE users SET name=%s,email=%s,password=%s WHERE id=%s",
                (encrypt(name), encrypt(email), password_hash, user_id))
    mysql.connection.commit()
    flash("User updated successfully")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_user/<int:user_id>')
def admin_delete_user(user_id):
    if 'admin' not in session:
        return redirect(url_for('admin_login'))
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM users WHERE id=%s", (user_id,))
    mysql.connection.commit()
    flash("User deleted successfully")
    return redirect(url_for('admin_dashboard'))

# =====================
# PRODUCT MANAGEMENT
# =====================
@app.route('/admin/add_product', methods=['POST'])
def add_product():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))
    name = sanitize(request.form['name'])
    price = request.form['price']
    description = sanitize(request.form['description'])
    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO products(product_name,price,description) VALUES(%s,%s,%s)",
                (name, price, description))
    mysql.connection.commit()
    flash("Product added successfully")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/update_product/<int:product_id>', methods=['POST'])
def update_product(product_id):
    if 'admin' not in session:
        return redirect(url_for('admin_login'))
    name = sanitize(request.form['name'])
    price = request.form['price']
    description = sanitize(request.form['description'])
    cur = mysql.connection.cursor()
    cur.execute("UPDATE products SET product_name=%s,price=%s,description=%s WHERE id=%s",
                (name, price, description, product_id))
    mysql.connection.commit()
    flash("Product updated successfully")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_product/<int:product_id>')
def delete_product(product_id):
    if 'admin' not in session:
        return redirect(url_for('admin_login'))
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM products WHERE id=%s", (product_id,))
    mysql.connection.commit()
    flash("Product deleted successfully")
    return redirect(url_for('admin_dashboard'))

# =====================
# USER REGISTER & LOGIN
# =====================
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name_input = sanitize(request.form['name'])
        email_input = sanitize(request.form['email'])
        password_input = request.form['password']

        if not valid_password(password_input):
            flash("Password must be at least 8 characters")
            return redirect(url_for('register'))

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users")
        users = cur.fetchall()
        for u in users:
            if decrypt(u[2]) == email_input:
                flash("Email already exists")
                return redirect(url_for('register'))

        password_hash = generate_password_hash(password_input)
        cur.execute("INSERT INTO users(name,email,password) VALUES(%s,%s,%s)",
                    (encrypt(name_input), encrypt(email_input), password_hash))
        mysql.connection.commit()
        flash("Registered successfully")
        return redirect(url_for('login'))
    return render_template("user_register.html")

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email_input = sanitize(request.form['email'])
        password_input = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users")
        users = cur.fetchall()
        user = None
        for u in users:
            if decrypt(u[2]) == email_input:
                user = u
                break

        if user and check_password_hash(user[3], password_input):
            session['user'] = user[0]
            return redirect(url_for('user_dashboard'))

        flash("Invalid login")
    return render_template("user_login.html")

# =====================
# USER DASHBOARD
# =====================
@app.route('/dashboard')
def user_dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM products")
    products = cur.fetchall()
    return render_template("user_dashboard.html", products=products)

# =====================
# LOGOUT
# =====================
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# =====================
# START APP
# =====================
if __name__ == "__main__":
    with app.app_context():
        create_default_admin()
    app.run(debug=True)