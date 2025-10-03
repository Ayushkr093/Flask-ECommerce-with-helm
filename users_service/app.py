import os
import time
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, Blueprint
import mysql.connector

# =========================
# Blueprint for /users
# =========================
users_bp = Blueprint(
    "users",
    __name__,
    url_prefix="/users",
    template_folder="templates"
)

# =========================
# Database config
# =========================
db_config = {
    'host': os.getenv('MYSQL_HOST', 'mysql'),
    'user': os.getenv('MYSQL_USER', 'root'),
    'password': os.getenv('MYSQL_PASSWORD', 'password'),
    'database': os.getenv('MYSQL_DB', 'microservices')
}

def get_db_connection():
    """Create and return a database connection with retry logic"""
    max_retries = 5
    retry_delay = 2
    for attempt in range(max_retries):
        try:
            conn = mysql.connector.connect(**db_config)
            return conn
        except mysql.connector.Error as err:
            print(f"DB connection attempt {attempt + 1} failed: {err}")
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
            else:
                raise

def init_db():
    """Initialize database tables"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                cash_balance DECIMAL(10,2) DEFAULT 0.00,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        cursor.close()
        conn.close()
        print("Database initialized successfully")
    except Exception as e:
        print(f"Error initializing database: {e}")

# =========================
# Routes (HTML pages)
# =========================
@users_bp.route('/')
def list_users():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM users ORDER BY created_at DESC')
        users = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template('list_users.html', users=users)
    except Exception as e:
        flash(f'Error loading users: {str(e)}', 'danger')
        return render_template('list_users.html', users=[])

@users_bp.route('/add', methods=['GET', 'POST'])
def add_user():
    if request.method == 'POST':
        try:
            name = request.form['name']
            email = request.form['email']
            cash_balance = float(request.form['cash_balance'])

            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO users (name, email, cash_balance) VALUES (%s, %s, %s)',
                (name, email, cash_balance)
            )
            conn.commit()
            cursor.close()
            conn.close()
            flash('User added successfully!', 'success')
            return redirect(url_for('users.list_users'))

        except mysql.connector.Error as err:
            if err.errno == 1062:
                flash('Error: Email already exists!', 'danger')
            else:
                flash(f'Error adding user: {str(err)}', 'danger')
        except ValueError:
            flash('Error: Invalid cash balance format!', 'danger')
        except Exception as e:
            flash(f'Error adding user: {str(e)}', 'danger')

    return render_template('add_user.html')

@users_bp.route('/edit/<int:user_id>', methods=['GET', 'POST'])
def edit_user(user_id):
    try:
        if request.method == 'POST':
            name = request.form['name']
            email = request.form['email']
            cash_balance = float(request.form['cash_balance'])

            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE users SET name=%s, email=%s, cash_balance=%s WHERE id=%s',
                (name, email, cash_balance, user_id)
            )
            conn.commit()
            cursor.close()
            conn.close()
            flash('User updated successfully!', 'success')
            return redirect(url_for('users.list_users'))

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM users WHERE id=%s', (user_id,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        if not user:
            flash('User not found!', 'danger')
            return redirect(url_for('users.list_users'))
        return render_template('edit_user.html', user=user)

    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('users.list_users'))

@users_bp.route('/delete/<int:user_id>')
def delete_user(user_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM users WHERE id=%s', (user_id,))
        conn.commit()
        cursor.close()
        conn.close()
        flash('User deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting user: {str(e)}', 'danger')
    return redirect(url_for('users.list_users'))

# =========================
# API Endpoints
# =========================
@users_bp.route('/api', methods=['GET'])
def api_get_users():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT id, name, email, cash_balance FROM users')
        users = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(users)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@users_bp.route('/api/<int:user_id>', methods=['GET'])
def api_get_user(user_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT id, name, email, cash_balance FROM users WHERE id=%s', (user_id,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        if user:
            return jsonify(user)
        return jsonify({'error': 'User not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@users_bp.route('/api', methods=['POST'])
def api_create_user():
    try:
        data = request.get_json()
        if not data or not all(k in data for k in ['name', 'email', 'cash_balance']):
            return jsonify({'error': 'Missing required fields'}), 400

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO users (name, email, cash_balance) VALUES (%s, %s, %s)',
            (data['name'], data['email'], float(data['cash_balance']))
        )
        conn.commit()
        user_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return jsonify({'id': user_id, 'message': 'User created successfully'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@users_bp.route('/api/<int:user_id>', methods=['PUT'])
def api_update_user(user_id):
    try:
        data = request.get_json()
        if not data or not all(k in data for k in ['name', 'email', 'cash_balance']):
            return jsonify({'error': 'Missing required fields'}), 400

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM users WHERE id=%s', (user_id,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({'error': 'User not found'}), 404

        cursor.execute(
            'UPDATE users SET name=%s, email=%s, cash_balance=%s WHERE id=%s',
            (data['name'], data['email'], float(data['cash_balance']), user_id)
        )
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'message': 'User updated successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@users_bp.route('/api/<int:user_id>', methods=['DELETE'])
def api_delete_user(user_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM users WHERE id=%s', (user_id,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({'error': 'User not found'}), 404

        cursor.execute('DELETE FROM users WHERE id=%s', (user_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'message': 'User deleted successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@users_bp.route('/health')
def health_check():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT 1')
        cursor.close()
        conn.close()
        return jsonify({'status': 'healthy', 'service': 'users'})
    except Exception as e:
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500

# =========================
# App Factory
# =========================
def create_app():
    app = Flask(__name__)
    app.secret_key = os.getenv("USERS_SERVICE_SECRET_KEY", "dev-secret-key")
    app.register_blueprint(users_bp)
    with app.app_context():
        init_db()
    return app

if __name__ == '__main__':
    PORT = int(os.environ.get("PORT", 80))
    DEBUG = os.environ.get("DEBUG", "True").lower() == "true"
    app = create_app()
    app.run(host='0.0.0.0', port=PORT, debug=DEBUG)
