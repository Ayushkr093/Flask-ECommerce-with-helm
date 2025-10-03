import os
import time
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, Blueprint
import mysql.connector

# =========================
# Blueprint for /products
# =========================
products_bp = Blueprint(
    "products",
    __name__,
    url_prefix="/products",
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
            CREATE TABLE IF NOT EXISTS products (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                description TEXT,
                price DECIMAL(10,2) NOT NULL,
                stock INT DEFAULT 0,
                category VARCHAR(50),
                image_url VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        cursor.close()
        conn.close()
        print("Database initialized successfully")
    except Exception as e:
        print(f"Error initializing database: {e}")

# =========================
# HTML Routes
# =========================
@products_bp.route('/')
def list_products():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM products ORDER BY created_at DESC')
        products = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template('list_products.html', products=products)
    except Exception as e:
        flash(f'Error loading products: {str(e)}', 'danger')
        return render_template('list_products.html', products=[])

@products_bp.route('/add', methods=['GET', 'POST'])
def add_product():
    if request.method == 'POST':
        try:
            name = request.form['name']
            description = request.form.get('description', '')
            price = float(request.form['price'])
            stock = int(request.form['stock'])
            category = request.form.get('category', '')
            image_url = request.form.get('image_url', '')

            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO products (name, description, price, stock, category, image_url) VALUES (%s, %s, %s, %s, %s, %s)',
                (name, description, price, stock, category, image_url)
            )
            conn.commit()
            cursor.close()
            conn.close()
            flash('Product added successfully!', 'success')
            return redirect(url_for('products.list_products'))

        except Exception as e:
            flash(f'Error adding product: {str(e)}', 'danger')

    return render_template('add_product.html')

@products_bp.route('/edit/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    try:
        if request.method == 'POST':
            name = request.form['name']
            description = request.form.get('description', '')
            price = float(request.form['price'])
            stock = int(request.form['stock'])
            category = request.form.get('category', '')
            image_url = request.form.get('image_url', '')

            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                '''UPDATE products SET name=%s, description=%s, price=%s, stock=%s, category=%s, image_url=%s
                   WHERE id=%s''',
                (name, description, price, stock, category, image_url, product_id)
            )
            conn.commit()
            cursor.close()
            conn.close()
            flash('Product updated successfully!', 'success')
            return redirect(url_for('products.list_products'))

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM products WHERE id=%s', (product_id,))
        product = cursor.fetchone()
        cursor.close()
        conn.close()
        if not product:
            flash('Product not found!', 'danger')
            return redirect(url_for('products.list_products'))
        return render_template('edit_product.html', product=product)

    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('products.list_products'))

@products_bp.route('/delete/<int:product_id>')
def delete_product(product_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM products WHERE id=%s', (product_id,))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Product deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting product: {str(e)}', 'danger')
    return redirect(url_for('products.list_products'))

# =========================
# API Endpoints
# =========================
@products_bp.route('/api', methods=['GET'])
def api_get_products():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT id, name, description, price, stock, category, image_url FROM products')
        products = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(products)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@products_bp.route('/api/<int:product_id>', methods=['GET'])
def api_get_product(product_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT id, name, description, price, stock, category, image_url FROM products WHERE id=%s', (product_id,))
        product = cursor.fetchone()
        cursor.close()
        conn.close()
        if product:
            return jsonify(product)
        return jsonify({'error': 'Product not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@products_bp.route('/api', methods=['POST'])
def api_create_product():
    try:
        data = request.get_json()
        if not data or not all(k in data for k in ['name', 'price', 'stock']):
            return jsonify({'error': 'Missing required fields: name, price, stock'}), 400

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO products (name, description, price, stock, category, image_url) VALUES (%s, %s, %s, %s, %s, %s)',
            (data['name'], data.get('description', ''), float(data['price']),
             int(data['stock']), data.get('category', ''), data.get('image_url', ''))
        )
        conn.commit()
        product_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return jsonify({'id': product_id, 'message': 'Product created successfully'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@products_bp.route('/api/<int:product_id>', methods=['PUT'])
def api_update_product(product_id):
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT id FROM products WHERE id=%s', (product_id,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({'error': 'Product not found'}), 404

        update_fields = []
        update_values = []
        for field in ['name', 'description', 'price', 'stock', 'category', 'image_url']:
            if field in data:
                update_fields.append(f'{field}=%s')
                if field in ['price']:
                    update_values.append(float(data[field]))
                elif field in ['stock']:
                    update_values.append(int(data[field]))
                else:
                    update_values.append(data[field])
        if not update_fields:
            cursor.close()
            conn.close()
            return jsonify({'error': 'No fields to update'}), 400

        update_values.append(product_id)
        update_query = f'UPDATE products SET {", ".join(update_fields)} WHERE id=%s'
        cursor.execute(update_query, update_values)
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'message': 'Product updated successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@products_bp.route('/api/<int:product_id>', methods=['DELETE'])
def api_delete_product(product_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM products WHERE id=%s', (product_id,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({'error': 'Product not found'}), 404
        cursor.execute('DELETE FROM products WHERE id=%s', (product_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'message': 'Product deleted successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@products_bp.route('/health')
def health_check():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT 1')
        cursor.close()
        conn.close()
        return jsonify({'status': 'healthy', 'service': 'products'})
    except Exception as e:
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500

# =========================
# App Factory
# =========================
def create_app():
    app = Flask(__name__)
    app.secret_key = os.getenv("PRODUCTS_SERVICE_SECRET_KEY", "dev-secret-key")
    app.register_blueprint(products_bp)
    with app.app_context():
        init_db()
    return app

if __name__ == '__main__':
    PORT = int(os.environ.get("PORT", 80))
    DEBUG = os.environ.get("DEBUG", "True").lower() == "true"
    app = create_app()
    app.run(host='0.0.0.0', port=PORT, debug=DEBUG)
