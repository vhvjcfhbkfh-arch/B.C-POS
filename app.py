from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_file
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3
from datetime import datetime
import os
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
import io
import random
import string

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SESSION_SECRET', 'dev-secret-key-change-in-production')
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@app.template_filter('format_number')
def format_number(value):
    """Format number with commas for thousands separator"""
    try:
        return "{:,.2f}".format(float(value))
    except (ValueError, TypeError):
        return value

DATABASE = 'pos_system.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def log_activity(user_id, user_name, action, details=None):
    """Log user activity to the database"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO activity_log (user_id, user_name, action, details, timestamp) VALUES (?, ?, ?, ?, ?)",
        (user_id, user_name, action, details, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    )
    conn.commit()
    conn.close()

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            stock INTEGER NOT NULL,
            image TEXT,
            description TEXT,
            buying_price REAL DEFAULT 0
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            total REAL NOT NULL,
            sold_by TEXT NOT NULL,
            date TEXT NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            subtotal REAL NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            amount REAL NOT NULL,
            date TEXT NOT NULL
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS recurring_expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            amount REAL NOT NULL,
            frequency TEXT NOT NULL,
            active INTEGER DEFAULT 1
        )
    ''')
    
    try:
        cursor.execute("ALTER TABLE expenses ADD COLUMN image TEXT")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE sales ADD COLUMN cash_amount REAL DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE sales ADD COLUMN mpesa_amount REAL DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE sales ADD COLUMN payment_mode TEXT DEFAULT 'Cash'")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE products ADD COLUMN buying_price REAL DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN phone TEXT")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN protected INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN created_date TEXT")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN last_login TEXT")
    except sqlite3.OperationalError:
        pass
    
    # Add business information fields for admin accounts
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN business_name TEXT")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN business_type TEXT")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN business_location TEXT")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN national_id TEXT")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN role_position TEXT")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN date_of_hire TEXT")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN contract_period TEXT")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN contract_document TEXT")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN passport_document TEXT")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN status TEXT DEFAULT 'Active'")
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN google_sheets_enabled INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    
    # Create activity log table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            user_name TEXT NOT NULL,
            action TEXT NOT NULL,
            details TEXT,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS terms_and_conditions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            last_updated TEXT NOT NULL,
            updated_by TEXT NOT NULL
        )
    ''')
    
    cursor.execute("SELECT COUNT(*) FROM users WHERE email = 'blackcelestial254@gmail.com'")
    developer_count = cursor.fetchone()[0]
    
    if developer_count == 0:
        developer_password = generate_password_hash(os.environ.get('SUPER_ADMIN_PASSWORD', 'Nathan@0792533282'))
        cursor.execute(
            "INSERT INTO users (name, email, password, role, phone, protected) VALUES (?, ?, ?, ?, ?, ?)",
            ('Black Celestial Developers', 'blackcelestial254@gmail.com', developer_password, 'developer', '0712062018', 1)
        )
    
    cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'")
    admin_count = cursor.fetchone()[0]
    
    if admin_count == 0:
        admin_password = generate_password_hash('admin123')
        cursor.execute(
            "INSERT INTO users (name, email, password, role, phone, protected) VALUES (?, ?, ?, ?, ?, ?)",
            ('Admin User', 'admin@pos.com', admin_password, 'admin', None, 0)
        )
        employee_password = generate_password_hash('employee123')
        cursor.execute(
            "INSERT INTO users (name, email, password, role, phone, protected) VALUES (?, ?, ?, ?, ?, ?)",
            ('Employee User', 'employee@pos.com', employee_password, 'employee', None, 0)
        )
    
    cursor.execute("SELECT COUNT(*) FROM terms_and_conditions")
    terms_count = cursor.fetchone()[0]
    
    if terms_count == 0:
        default_terms = """Welcome to B.C POS - BlackCelestial Developers Point of Sale System.

Terms and Conditions:
1. This system is for authorized users only.
2. All transactions are recorded and monitored.
3. Unauthorized access or misuse is prohibited.
4. Users are responsible for maintaining the confidentiality of their passwords.
5. The system administrator reserves the right to modify these terms at any time.

By using this system, you agree to abide by these terms and conditions."""
        cursor.execute(
            "INSERT INTO terms_and_conditions (content, last_updated, updated_by) VALUES (?, ?, ?)",
            (default_terms, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'System')
        )
    
    conn.commit()
    conn.close()

class User(UserMixin):
    def __init__(self, id, name, email, role, phone=None, protected=0):
        self.id = id
        self.name = name
        self.email = email
        self.role = role
        self.phone = phone
        self.protected = protected

@login_manager.user_loader
def load_user(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user_data = cursor.fetchone()
    conn.close()
    
    if user_data:
        user_dict = dict(user_data)
        return User(
            user_dict['id'], 
            user_dict['name'], 
            user_dict['email'], 
            user_dict['role'],
            user_dict.get('phone'),
            user_dict.get('protected', 0)
        )
    return None

@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role in ['admin', 'developer']:
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('employee_sell'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        if not email or not password:
            flash('Email and password are required', 'error')
            return render_template('login.html')
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        user_data = cursor.fetchone()
        conn.close()
        
        if user_data and check_password_hash(user_data['password'], password):
            user_dict = dict(user_data)
            user = User(
                user_dict['id'], 
                user_dict['name'], 
                user_dict['email'], 
                user_dict['role'],
                user_dict.get('phone'),
                user_dict.get('protected', 0)
            )
            login_user(user)
            
            # Log login activity
            log_activity(user.id, user.name, 'Login', f'Logged in from {request.remote_addr}')
            
            if user.role in ['admin', 'developer']:
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('employee_sell'))
        else:
            flash('Invalid email or password', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    # Log logout activity
    log_activity(current_user.id, current_user.name, 'Logout')
    logout_user()
    return redirect(url_for('login'))

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    """Request password reset via email or phone"""
    if request.method == 'POST':
        identifier = request.form.get('identifier')  # email or phone
        
        if not identifier:
            flash('Please enter your email or phone number', 'error')
            return render_template('forgot_password.html')
        
        conn = get_db()
        cursor = conn.cursor()
        
        # Check if user exists by email or phone
        cursor.execute(
            "SELECT * FROM users WHERE email = ? OR phone = ?",
            (identifier, identifier)
        )
        user = cursor.fetchone()
        
        if not user:
            # Don't reveal if user exists or not for security
            flash('If an account exists with this information, a verification code has been generated.', 'info')
            conn.close()
            return render_template('forgot_password.html')
        
        # Generate 6-digit verification code
        verification_code = ''.join(random.choices(string.digits, k=6))
        
        # Store token (expires in 30 minutes)
        from datetime import timedelta
        expires_at = (datetime.now() + timedelta(minutes=30)).strftime('%Y-%m-%d %H:%M:%S')
        
        cursor.execute(
            "INSERT INTO password_reset_tokens (user_id, token, created_at, expires_at, used) VALUES (?, ?, ?, ?, 0)",
            (user['id'], verification_code, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), expires_at)
        )
        conn.commit()
        conn.close()
        
        # In production, send via SMS/Email. For now, display it (development mode)
        flash(f'Verification code: {verification_code} (Valid for 30 minutes)', 'success')
        flash('In production, this code would be sent via SMS/Email', 'info')
        
        # Log activity
        log_activity(user['id'], user['name'], 'Password Reset Request', f'Requested via {identifier}')
        
        return redirect(url_for('verify_reset_code', identifier=identifier))
    
    return render_template('forgot_password.html')

@app.route('/verify-reset-code', methods=['GET', 'POST'])
def verify_reset_code():
    """Verify the reset code and allow password reset"""
    identifier = request.args.get('identifier') or request.form.get('identifier')
    
    if request.method == 'POST':
        code = request.form.get('code')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        if not all([code, new_password, confirm_password]):
            flash('All fields are required', 'error')
            return render_template('verify_reset_code.html', identifier=identifier)
        
        if new_password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('verify_reset_code.html', identifier=identifier)
        
        if len(new_password) < 6:
            flash('Password must be at least 6 characters', 'error')
            return render_template('verify_reset_code.html', identifier=identifier)
        
        conn = get_db()
        cursor = conn.cursor()
        
        # Get user
        cursor.execute(
            "SELECT * FROM users WHERE email = ? OR phone = ?",
            (identifier, identifier)
        )
        user = cursor.fetchone()
        
        if not user:
            flash('Invalid request', 'error')
            conn.close()
            return redirect(url_for('login'))
        
        # Verify token
        cursor.execute(
            """SELECT * FROM password_reset_tokens 
               WHERE user_id = ? AND token = ? AND used = 0 
               AND datetime(expires_at) > datetime('now', 'localtime')
               ORDER BY id DESC LIMIT 1""",
            (user['id'], code)
        )
        token = cursor.fetchone()
        
        if not token:
            flash('Invalid or expired verification code', 'error')
            conn.close()
            return render_template('verify_reset_code.html', identifier=identifier)
        
        # Update password
        hashed_password = generate_password_hash(new_password)
        cursor.execute(
            "UPDATE users SET password = ? WHERE id = ?",
            (hashed_password, user['id'])
        )
        
        # Mark token as used
        cursor.execute(
            "UPDATE password_reset_tokens SET used = 1 WHERE id = ?",
            (token['id'],)
        )
        
        conn.commit()
        conn.close()
        
        # Log activity
        log_activity(user['id'], user['name'], 'Password Reset', 'Password successfully reset')
        
        flash('Password reset successful! Please login with your new password.', 'success')
        return redirect(url_for('login'))
    
    return render_template('verify_reset_code.html', identifier=identifier)

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role not in ['admin', 'developer']:
        flash('Access denied', 'error')
        return redirect(url_for('employee_sell'))
    
    conn = get_db()
    cursor = conn.cursor()
    
    today = datetime.now().strftime('%Y-%m-%d')
    
    cursor.execute("SELECT SUM(total) as total_sales FROM sales WHERE date = ?", (today,))
    total_sales = cursor.fetchone()['total_sales'] or 0
    
    cursor.execute("SELECT SUM(amount) as total_expenses FROM expenses WHERE date = ?", (today,))
    daily_expenses = cursor.fetchone()['total_expenses'] or 0
    
    cursor.execute("SELECT SUM(amount) as recurring_total FROM recurring_expenses WHERE active = 1")
    recurring_expenses = cursor.fetchone()['recurring_total'] or 0
    
    total_expenses = daily_expenses + recurring_expenses
    
    cursor.execute("""
        SELECT SUM(s.quantity * COALESCE(p.buying_price, 0)) as total_buying_cost
        FROM sales s
        LEFT JOIN products p ON s.product_id = p.id
        WHERE s.date = ?
    """, (today,))
    total_buying_cost = cursor.fetchone()['total_buying_cost'] or 0
    
    profit = total_sales - total_buying_cost - total_expenses
    
    cursor.execute("SELECT COUNT(*) as low_stock FROM products WHERE stock <= 3")
    low_stock_count = cursor.fetchone()['low_stock']
    
    cursor.execute("SELECT COUNT(*) as total_products FROM products")
    total_products = cursor.fetchone()['total_products']
    
    cursor.execute("""
        SELECT product_name, SUM(quantity) as total_qty, SUM(total) as total_sales
        FROM sales
        GROUP BY product_name
        ORDER BY total_qty DESC
        LIMIT 5
    """)
    top_products = cursor.fetchall()
    
    cursor.execute("""
        SELECT s.*, p.name as product_name
        FROM sales s
        LEFT JOIN products p ON s.product_id = p.id
        ORDER BY s.id DESC
        LIMIT 10
    """)
    recent_sales = cursor.fetchall()
    
    conn.close()
    
    return render_template('admin/dashboard.html', 
                         total_sales=total_sales,
                         total_expenses=total_expenses,
                         total_buying_cost=total_buying_cost,
                         profit=profit,
                         low_stock_count=low_stock_count,
                         total_products=total_products,
                         top_products=top_products,
                         recent_sales=recent_sales)

@app.route('/admin/products')
@login_required
def admin_products():
    if current_user.role not in ['admin', 'developer']:
        flash('Access denied', 'error')
        return redirect(url_for('employee_sell'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products ORDER BY name")
    products = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return render_template('admin/products.html', products=products)

@app.route('/admin/products/add', methods=['POST'])
@login_required
def add_product():
    if current_user.role not in ['admin', 'developer']:
        return jsonify({'success': False, 'message': 'Access denied'})
    
    name = request.form.get('name')
    price_str = request.form.get('price')
    buying_price_str = request.form.get('buying_price', '0')
    stock_str = request.form.get('stock')
    description = request.form.get('description', '')
    
    if not name or not price_str or not stock_str:
        flash('Name, price, and stock are required fields', 'error')
        return redirect(url_for('admin_products'))
    
    try:
        price = float(price_str)
        buying_price = float(buying_price_str) if buying_price_str else 0
        stock = int(stock_str)
    except ValueError:
        flash('Price and stock must be valid numbers', 'error')
        return redirect(url_for('admin_products'))
    
    image_path = None
    if 'image' in request.files:
        file = request.files['image']
        if file and file.filename:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            image_path = f'uploads/{filename}'
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO products (name, price, buying_price, stock, image, description) VALUES (?, ?, ?, ?, ?, ?)",
        (name, price, buying_price, stock, image_path, description)
    )
    conn.commit()
    conn.close()
    
    # Log activity
    log_activity(current_user.id, current_user.name, 'Add Product', f'Added product: {name}')
    
    flash('Product added successfully', 'success')
    return redirect(url_for('admin_products'))

@app.route('/admin/products/edit/<int:id>', methods=['POST'])
@login_required
def edit_product(id):
    if current_user.role not in ['admin', 'developer']:
        return jsonify({'success': False, 'message': 'Access denied'})
    
    name = request.form.get('name')
    price_str = request.form.get('price')
    buying_price_str = request.form.get('buying_price', '0')
    stock_str = request.form.get('stock')
    description = request.form.get('description', '')
    
    if not name or not price_str or not stock_str:
        flash('Name, price, and stock are required fields', 'error')
        return redirect(url_for('admin_products'))
    
    try:
        price = float(price_str)
        buying_price = float(buying_price_str) if buying_price_str else 0
        stock = int(stock_str)
    except ValueError:
        flash('Price and stock must be valid numbers', 'error')
        return redirect(url_for('admin_products'))
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT image FROM products WHERE id = ?", (id,))
    current_image = cursor.fetchone()['image']
    image_path = current_image
    
    if 'image' in request.files:
        file = request.files['image']
        if file and file.filename:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            image_path = f'uploads/{filename}'
    
    cursor.execute(
        "UPDATE products SET name = ?, price = ?, buying_price = ?, stock = ?, image = ?, description = ? WHERE id = ?",
        (name, price, buying_price, stock, image_path, description, id)
    )
    conn.commit()
    conn.close()
    
    # Log activity
    log_activity(current_user.id, current_user.name, 'Edit Product', f'Updated product: {name}')
    
    flash('Product updated successfully', 'success')
    return redirect(url_for('admin_products'))

@app.route('/admin/products/delete/<int:id>')
@login_required
def delete_product(id):
    if current_user.role not in ['admin', 'developer']:
        flash('Access denied', 'error')
        return redirect(url_for('employee_sell'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM products WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    
    flash('Product deleted successfully', 'success')
    return redirect(url_for('admin_products'))

@app.route('/admin/expenses')
@login_required
def admin_expenses():
    if current_user.role not in ['admin', 'developer']:
        flash('Access denied', 'error')
        return redirect(url_for('employee_sell'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM expenses ORDER BY date DESC, id DESC")
    expenses = cursor.fetchall()
    
    cursor.execute("SELECT SUM(amount) as total FROM expenses")
    total_expenses = cursor.fetchone()['total'] or 0
    
    conn.close()
    
    return render_template('admin/expenses.html', expenses=expenses, total_expenses=total_expenses)

@app.route('/admin/expenses/add', methods=['POST'])
@login_required
def add_expense():
    if current_user.role not in ['admin', 'developer']:
        return jsonify({'success': False, 'message': 'Access denied'})
    
    description = request.form.get('description')
    amount_str = request.form.get('amount')
    
    if not description or not amount_str:
        flash('Description and amount are required fields', 'error')
        return redirect(url_for('admin_expenses'))
    
    try:
        amount = float(amount_str)
    except ValueError:
        flash('Amount must be a valid number', 'error')
        return redirect(url_for('admin_expenses'))
    
    image_path = None
    if 'image' in request.files:
        file = request.files['image']
        if file and file.filename:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            image_path = f'uploads/{filename}'
    
    date = datetime.now().strftime('%Y-%m-%d')
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO expenses (description, amount, date, image) VALUES (?, ?, ?, ?)",
        (description, amount, date, image_path)
    )
    conn.commit()
    conn.close()
    
    flash('Expense added successfully', 'success')
    return redirect(url_for('admin_expenses'))

@app.route('/admin/recurring-expenses')
@login_required
def admin_recurring_expenses():
    if current_user.role not in ['admin', 'developer']:
        flash('Access denied', 'error')
        return redirect(url_for('employee_sell'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM recurring_expenses ORDER BY name")
    recurring = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return jsonify(recurring)

@app.route('/admin/recurring-expenses/add', methods=['POST'])
@login_required
def add_recurring_expense():
    if current_user.role not in ['admin', 'developer']:
        return jsonify({'success': False, 'message': 'Access denied'})
    
    name = request.form.get('name')
    amount_str = request.form.get('amount')
    frequency = request.form.get('frequency')
    
    if not name or not amount_str or not frequency:
        return jsonify({'success': False, 'message': 'All fields are required'})
    
    try:
        amount = float(amount_str)
    except ValueError:
        return jsonify({'success': False, 'message': 'Amount must be a valid number'})
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO recurring_expenses (name, amount, frequency, active) VALUES (?, ?, ?, 1)",
        (name, amount, frequency)
    )
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Recurring expense added successfully'})

@app.route('/admin/recurring-expenses/toggle/<int:id>', methods=['POST'])
@login_required
def toggle_recurring_expense(id):
    if current_user.role not in ['admin', 'developer']:
        return jsonify({'success': False, 'message': 'Access denied'})
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT active FROM recurring_expenses WHERE id = ?", (id,))
    current = cursor.fetchone()
    
    if current:
        new_status = 0 if current['active'] == 1 else 1
        cursor.execute("UPDATE recurring_expenses SET active = ? WHERE id = ?", (new_status, id))
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'active': new_status})
    
    conn.close()
    return jsonify({'success': False, 'message': 'Recurring expense not found'})

@app.route('/admin/recurring-expenses/delete/<int:id>', methods=['POST'])
@login_required
def delete_recurring_expense(id):
    if current_user.role not in ['admin', 'developer']:
        return jsonify({'success': False, 'message': 'Access denied'})
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM recurring_expenses WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Recurring expense deleted'})

@app.route('/admin/sales')
@login_required
def admin_sales():
    if current_user.role not in ['admin', 'developer']:
        flash('Access denied', 'error')
        return redirect(url_for('employee_sell'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sales ORDER BY date DESC, id DESC")
    sales = cursor.fetchall()
    conn.close()
    
    today_date = datetime.now().strftime('%Y-%m-%d')
    return render_template('admin/sales.html', sales=sales, today_date=today_date)

@app.route('/employee/sell')
@login_required
def employee_sell():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE stock > 0 ORDER BY name")
    products = cursor.fetchall()
    conn.close()
    
    return render_template('employee/sell.html', products=products)

@app.route('/employee/cart/add', methods=['POST'])
@login_required
def add_to_cart():
    product_id = request.form.get('product_id')
    quantity = request.form.get('quantity', 1)
    
    try:
        product_id = int(product_id)
        quantity = int(quantity)
    except ValueError:
        return jsonify({'success': False, 'message': 'Invalid data'})
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    product = cursor.fetchone()
    
    if not product or product['stock'] < quantity:
        conn.close()
        return jsonify({'success': False, 'message': 'Product not available or insufficient stock'})
    
    cursor.execute(
        "SELECT * FROM cart WHERE user_id = ? AND product_id = ?",
        (current_user.id, product_id)
    )
    existing = cursor.fetchone()
    
    if existing:
        new_qty = existing['quantity'] + quantity
        if product['stock'] < new_qty:
            conn.close()
            return jsonify({'success': False, 'message': 'Insufficient stock'})
        
        cursor.execute(
            "UPDATE cart SET quantity = ?, subtotal = ? WHERE id = ?",
            (new_qty, product['price'] * new_qty, existing['id'])
        )
    else:
        cursor.execute(
            "INSERT INTO cart (user_id, product_id, product_name, quantity, price, subtotal) VALUES (?, ?, ?, ?, ?, ?)",
            (current_user.id, product_id, product['name'], quantity, product['price'], product['price'] * quantity)
        )
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Added to cart'})

@app.route('/employee/cart/items')
@login_required
def get_cart_items():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM cart WHERE user_id = ?", (current_user.id,))
    items = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    total = sum(item['subtotal'] for item in items)
    return jsonify({'items': items, 'total': total})

@app.route('/employee/cart/remove/<int:item_id>', methods=['POST'])
@login_required
def remove_from_cart(item_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM cart WHERE id = ? AND user_id = ?", (item_id, current_user.id))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Item removed from cart'})

@app.route('/employee/cart/clear', methods=['POST'])
@login_required
def clear_cart():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM cart WHERE user_id = ?", (current_user.id,))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Cart cleared'})

@app.route('/employee/cart/checkout', methods=['POST'])
@login_required
def checkout_cart():
    cash_amount_str = request.form.get('cash_amount', '0')
    mpesa_amount_str = request.form.get('mpesa_amount', '0')
    
    try:
        cash_amount = float(cash_amount_str) if cash_amount_str else 0
        mpesa_amount = float(mpesa_amount_str) if mpesa_amount_str else 0
    except ValueError:
        return jsonify({'success': False, 'message': 'Invalid payment amounts'})
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM cart WHERE user_id = ?", (current_user.id,))
    cart_items = cursor.fetchall()
    
    if not cart_items:
        conn.close()
        return jsonify({'success': False, 'message': 'Cart is empty'})
    
    total = sum(item['subtotal'] for item in cart_items)
    payment_total = cash_amount + mpesa_amount
    
    if abs(payment_total - total) > 0.01:
        conn.close()
        return jsonify({'success': False, 'message': f'Payment mismatch! Expected KES {total:.2f}, received KES {payment_total:.2f}'})
    
    payment_mode = 'Cash' if mpesa_amount == 0 else ('M-Pesa' if cash_amount == 0 else 'Mixed')
    date = datetime.now().strftime('%Y-%m-%d')
    
    for item in cart_items:
        cursor.execute("SELECT stock FROM products WHERE id = ?", (item['product_id'],))
        product = cursor.fetchone()
        
        if product['stock'] < item['quantity']:
            conn.close()
            return jsonify({'success': False, 'message': f'Insufficient stock for {item["product_name"]}'})
        
        new_stock = product['stock'] - item['quantity']
        cursor.execute("UPDATE products SET stock = ? WHERE id = ?", (new_stock, item['product_id']))
        
        cursor.execute(
            "INSERT INTO sales (product_id, product_name, quantity, total, sold_by, date, cash_amount, mpesa_amount, payment_mode) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (item['product_id'], item['product_name'], item['quantity'], item['subtotal'], current_user.name, date, 
             cash_amount * (item['subtotal'] / total), mpesa_amount * (item['subtotal'] / total), payment_mode)
        )
    
    cursor.execute("DELETE FROM cart WHERE user_id = ?", (current_user.id,))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': f'Sale completed! Total: KES {total:.2f} ({payment_mode})', 'total': total})

@app.route('/employee/sell/process', methods=['POST'])
@login_required
def process_sale():
    product_id_str = request.form.get('product_id')
    quantity_str = request.form.get('quantity')
    cash_amount_str = request.form.get('cash_amount', '0')
    mpesa_amount_str = request.form.get('mpesa_amount', '0')
    
    if not product_id_str or not quantity_str:
        flash('Product and quantity are required fields', 'error')
        return redirect(url_for('employee_sell'))
    
    try:
        product_id = int(product_id_str)
        quantity = int(quantity_str)
        cash_amount = float(cash_amount_str) if cash_amount_str else 0
        mpesa_amount = float(mpesa_amount_str) if mpesa_amount_str else 0
    except ValueError:
        flash('All amounts must be valid numbers', 'error')
        return redirect(url_for('employee_sell'))
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    product = cursor.fetchone()
    
    if not product:
        flash('Product not found', 'error')
        return redirect(url_for('employee_sell'))
    
    if product['stock'] < quantity:
        flash('Insufficient stock', 'error')
        return redirect(url_for('employee_sell'))
    
    total = product['price'] * quantity
    payment_total = cash_amount + mpesa_amount
    
    if abs(payment_total - total) > 0.01:
        flash(f'Payment mismatch! Expected KES {total:.2f}, but received KES {payment_total:.2f}', 'error')
        return redirect(url_for('employee_sell'))
    
    payment_mode = 'Cash' if mpesa_amount == 0 else ('M-Pesa' if cash_amount == 0 else 'Mixed')
    
    new_stock = product['stock'] - quantity
    date = datetime.now().strftime('%Y-%m-%d')
    
    cursor.execute("UPDATE products SET stock = ? WHERE id = ?", (new_stock, product_id))
    
    cursor.execute(
        "INSERT INTO sales (product_id, product_name, quantity, total, sold_by, date, cash_amount, mpesa_amount, payment_mode) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (product_id, product['name'], quantity, total, current_user.name, date, cash_amount, mpesa_amount, payment_mode)
    )
    
    conn.commit()
    conn.close()
    
    flash(f'Sale completed! Total: KES {total:.2f} ({payment_mode})', 'success')
    return redirect(url_for('employee_sell'))

@app.route('/employee/sales')
@login_required
def employee_sales():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sales WHERE sold_by = ? ORDER BY date DESC, id DESC", (current_user.name,))
    sales = cursor.fetchall()
    conn.close()
    
    return render_template('employee/sales.html', sales=sales)

@app.route('/api/search_products')
@login_required
def search_products():
    query = request.args.get('q', '').lower()
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM products WHERE LOWER(name) LIKE ? AND stock > 0",
        (f'%{query}%',)
    )
    products = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return jsonify(products)

@app.route('/admin/export/daily-sales')
@login_required
def export_daily_sales():
    if current_user.role not in ['admin', 'developer']:
        flash('Access denied', 'error')
        return redirect(url_for('employee_sell'))
    
    date_param = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM sales WHERE date = ? ORDER BY id",
        (date_param,)
    )
    sales = cursor.fetchall()
    conn.close()
    
    wb = Workbook()
    ws = wb.active
    ws.title = f"Sales {date_param}"
    
    headers = ['Sale ID', 'Date', 'Product', 'Quantity', 'Total (KES)', 'Cash (KES)', 'M-Pesa (KES)', 'Payment Mode', 'Sold By']
    ws.append(headers)
    
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal='center')
    
    for sale in sales:
        ws.append([
            sale['id'],
            sale['date'],
            sale['product_name'],
            sale['quantity'],
            f"{sale['total']:.2f}",
            f"{sale['cash_amount'] if sale['cash_amount'] else 0:.2f}",
            f"{sale['mpesa_amount'] if sale['mpesa_amount'] else 0:.2f}",
            sale['payment_mode'] if sale['payment_mode'] else 'Cash',
            sale['sold_by']
        ])
    
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    filename = f"daily_sales_{date_param}.xlsx"
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=filename
    )

@app.route('/admin/terms')
@login_required
def admin_terms():
    if current_user.role != 'developer':
        flash('Access denied. Only developers can manage Terms & Conditions.', 'error')
        return redirect(url_for('admin_dashboard'))
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Get current terms
    cursor.execute("SELECT * FROM terms_and_conditions ORDER BY id DESC LIMIT 1")
    terms = cursor.fetchone()
    
    # Get terms history (last 10 versions)
    cursor.execute("SELECT * FROM terms_and_conditions ORDER BY id DESC LIMIT 10")
    terms_history = cursor.fetchall()
    
    # Get current terms ID for comparison
    current_terms_id = terms['id'] if terms else None
    
    conn.close()
    
    return render_template('admin/terms.html', 
                         terms=terms, 
                         terms_history=terms_history,
                         current_terms_id=current_terms_id)

@app.route('/admin/terms/update', methods=['POST'])
@login_required
def update_terms():
    if current_user.role != 'developer':
        return jsonify({'success': False, 'message': 'Access denied'})
    
    content = request.form.get('content')
    
    if not content:
        flash('Terms and conditions content is required', 'error')
        return redirect(url_for('admin_terms'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO terms_and_conditions (content, last_updated, updated_by) VALUES (?, ?, ?)",
        (content, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), current_user.name)
    )
    conn.commit()
    conn.close()
    
    flash('Terms and conditions updated successfully', 'success')
    return redirect(url_for('admin_terms'))

@app.route('/admin/terms/version/<int:version_id>')
@login_required
def get_terms_version(version_id):
    if current_user.role != 'developer':
        return jsonify({'success': False, 'message': 'Access denied'})
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM terms_and_conditions WHERE id = ?", (version_id,))
    version = cursor.fetchone()
    conn.close()
    
    if version:
        return jsonify({
            'success': True,
            'version': {
                'id': version['id'],
                'content': version['content'],
                'last_updated': version['last_updated'],
                'updated_by': version['updated_by']
            }
        })
    else:
        return jsonify({'success': False, 'message': 'Version not found'})

@app.route('/admin/users')
@login_required
def admin_users():
    if current_user.role not in ['admin', 'developer']:
        flash('Access denied', 'error')
        return redirect(url_for('admin_dashboard'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users ORDER BY role, name")
    users = cursor.fetchall()
    conn.close()
    
    return render_template('admin/users.html', users=users)

@app.route('/admin/users/delete/<int:user_id>', methods=['POST'])
@login_required
def delete_user(user_id):
    if current_user.role not in ['admin', 'developer']:
        return jsonify({'success': False, 'message': 'Access denied'})
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Check if user is protected (super admin)
    cursor.execute("SELECT protected FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'success': False, 'message': 'User not found'})
    
    if user['protected'] == 1:
        conn.close()
        return jsonify({'success': False, 'message': 'Cannot delete protected super admin account'})
    
    # Don't allow deleting yourself
    if user_id == current_user.id:
        conn.close()
        return jsonify({'success': False, 'message': 'Cannot delete your own account'})
    
    cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'User deleted successfully'})

@app.route('/admin/users/add', methods=['POST'])
@login_required
def add_user():
    if current_user.role not in ['admin', 'developer']:
        flash('Access denied', 'error')
        return redirect(url_for('admin_users'))
    
    name = request.form.get('name')
    email = request.form.get('email')
    password = request.form.get('password')
    role = request.form.get('role')
    phone = request.form.get('phone', '')
    
    if not all([name, email, password, role]):
        flash('All fields are required', 'error')
        return redirect(url_for('admin_users'))
    
    if len(password) < 6:
        flash('Password must be at least 6 characters long', 'error')
        return redirect(url_for('admin_users'))
    
    if role not in ['admin', 'employee']:
        flash('Invalid role selected', 'error')
        return redirect(url_for('admin_users'))
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Check if email already exists
    cursor.execute("SELECT COUNT(*) FROM users WHERE email = ?", (email,))
    if cursor.fetchone()[0] > 0:
        conn.close()
        flash('Email already exists', 'error')
        return redirect(url_for('admin_users'))
    
    # Hash password and insert user
    hashed_password = generate_password_hash(password)
    cursor.execute(
        "INSERT INTO users (name, email, password, role, phone, protected, created_date) VALUES (?, ?, ?, ?, ?, 0, ?)",
        (name, email, hashed_password, role, phone, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    )
    
    conn.commit()
    conn.close()
    
    flash(f'User {name} added successfully', 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/sell')
@login_required
def admin_sell():
    if current_user.role not in ['admin', 'developer']:
        flash('Access denied', 'error')
        return redirect(url_for('admin_dashboard'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE stock > 0 ORDER BY name")
    products = cursor.fetchall()
    conn.close()
    
    return render_template('employee/sell.html', products=products)

@app.route('/admin/sales/edit/<int:sale_id>', methods=['POST'])
@login_required
def edit_sale(sale_id):
    if current_user.role not in ['admin', 'developer']:
        return jsonify({'success': False, 'message': 'Access denied'})
    
    quantity = request.form.get('quantity')
    total = request.form.get('total')
    cash_amount = request.form.get('cash_amount', '0')
    mpesa_amount = request.form.get('mpesa_amount', '0')
    payment_mode = request.form.get('payment_mode')
    
    try:
        quantity = int(quantity)
        total = float(total)
        cash_amount = float(cash_amount) if cash_amount else 0
        mpesa_amount = float(mpesa_amount) if mpesa_amount else 0
    except ValueError:
        flash('Invalid numeric values', 'error')
        return redirect(url_for('admin_sales'))
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Update the sale record
    cursor.execute("""
        UPDATE sales 
        SET quantity = ?, total = ?, cash_amount = ?, mpesa_amount = ?, payment_mode = ?
        WHERE id = ?
    """, (quantity, total, cash_amount, mpesa_amount, payment_mode, sale_id))
    
    conn.commit()
    conn.close()
    
    flash('Sale updated successfully', 'success')
    return redirect(url_for('admin_sales'))

@app.route('/admin/sales/delete/<int:sale_id>', methods=['POST'])
@login_required
def delete_sale(sale_id):
    if current_user.role not in ['admin', 'developer']:
        return jsonify({'success': False, 'message': 'Access denied'})
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Get sale details before deletion
    cursor.execute("SELECT * FROM sales WHERE id = ?", (sale_id,))
    sale = cursor.fetchone()
    
    if not sale:
        conn.close()
        return jsonify({'success': False, 'message': 'Sale not found'})
    
    # Restore stock
    cursor.execute("SELECT stock FROM products WHERE id = ?", (sale['product_id'],))
    product = cursor.fetchone()
    
    if product:
        new_stock = product['stock'] + sale['quantity']
        cursor.execute("UPDATE products SET stock = ? WHERE id = ?", (new_stock, sale['product_id']))
    
    # Delete the sale
    cursor.execute("DELETE FROM sales WHERE id = ?", (sale_id,))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Sale deleted successfully'})

@app.route('/employee/close-stock', methods=['POST'])
@login_required
def close_stock():
    """Employee closes stock for the day - sends report to admin automatically"""
    today = datetime.now().strftime('%Y-%m-%d')
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Check if already closed today
    cursor.execute(
        "SELECT COUNT(*) FROM stock_closures WHERE user_id = ? AND closure_date = ?",
        (current_user.id, today)
    )
    if cursor.fetchone()[0] > 0:
        conn.close()
        return jsonify({'success': False, 'message': 'Stock already closed for today'})
    
    # Get today's sales for this employee
    cursor.execute(
        "SELECT SUM(total) as total_sales, SUM(quantity) as total_items FROM sales WHERE sold_by = ? AND date = ?",
        (current_user.name, today)
    )
    result = cursor.fetchone()
    total_sales = result['total_sales'] or 0
    total_items = result['total_items'] or 0
    
    # Record stock closure
    cursor.execute(
        "INSERT INTO stock_closures (user_id, user_name, closure_date, total_sales, total_items, report_sent) VALUES (?, ?, ?, ?, ?, 1)",
        (current_user.id, current_user.name, today, total_sales, total_items)
    )
    
    conn.commit()
    conn.close()
    
    # Log activity
    log_activity(current_user.id, current_user.name, 'Close Stock', f'Closed stock for {today}. Sales: KES {total_sales:.2f}, Items: {total_items}')
    
    return jsonify({
        'success': True, 
        'message': f'Stock closed. Total sales: KES {total_sales:.2f}, Items sold: {total_items}'
    })

@app.route('/employee/export-stock-pdf')
@login_required
def export_stock_pdf():
    """Export employee's daily sales and current stock as Excel (named PDF for user clarity)"""
    today = datetime.now().strftime('%Y-%m-%d')
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Get today's sales
    cursor.execute(
        "SELECT * FROM sales WHERE sold_by = ? AND date = ? ORDER BY id",
        (current_user.name, today)
    )
    sales = cursor.fetchall()
    
    # Get current stock levels
    cursor.execute("SELECT * FROM products ORDER BY name")
    products = cursor.fetchall()
    
    conn.close()
    
    # Create Excel workbook
    wb = Workbook()
    
    # Sales sheet
    ws_sales = wb.active
    ws_sales.title = "Daily Sales"
    
    headers = ['Date', 'Product', 'Quantity', 'Total (KES)', 'Cash (KES)', 'M-Pesa (KES)', 'Payment Mode']
    ws_sales.append(headers)
    
    for cell in ws_sales[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal='center')
    
    total_sales = 0
    total_qty = 0
    for sale in sales:
        ws_sales.append([
            sale['date'],
            sale['product_name'],
            sale['quantity'],
            f"{sale['total']:.2f}",
            f"{sale['cash_amount'] if sale['cash_amount'] else 0:.2f}",
            f"{sale['mpesa_amount'] if sale['mpesa_amount'] else 0:.2f}",
            sale['payment_mode'] if sale['payment_mode'] else 'Cash'
        ])
        total_sales += sale['total']
        total_qty += sale['quantity']
    
    # Add totals row
    ws_sales.append(['TOTAL', '', total_qty, f"{total_sales:.2f}", '', '', ''])
    last_row = ws_sales.max_row
    for cell in ws_sales[last_row]:
        cell.font = Font(bold=True)
    
    # Stock sheet
    ws_stock = wb.create_sheet("Current Stock")
    stock_headers = ['Product', 'Current Stock', 'Selling Price (KES)', 'Status']
    ws_stock.append(stock_headers)
    
    for cell in ws_stock[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal='center')
    
    for product in products:
        status = 'Low Stock' if product['stock'] <= 3 else 'OK'
        ws_stock.append([
            product['name'],
            product['stock'],
            f"{product['price']:.2f}",
            status
        ])
    
    # Auto-size columns
    for ws in [ws_sales, ws_stock]:
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    filename = f"stock_report_{current_user.name}_{today}.xlsx"
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=filename
    )

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
