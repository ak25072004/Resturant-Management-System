import os
import sqlite3
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)
DB_FILE = 'restaurant.db'

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            availability INTEGER DEFAULT 1
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            table_number TEXT NOT NULL,
            items TEXT NOT NULL,
            total_price REAL NOT NULL,
            status TEXT DEFAULT 'PENDING',
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('SELECT COUNT(*) FROM menu')
    if cursor.fetchone()[0] == 0:
        sample_menu = [
            ('Truffle Mushroom Risotto', 'Entree', 24.50),
            ('Pan-Seared Atlantic Salmon', 'Entree', 28.00),
            ('Smoked Burrata Salad', 'Appetizer', 16.50),
            ('Crispy Calamari Fritti', 'Appetizer', 15.00),
            ('Classic Madagascar Vanilla Crème Brûlée', 'Dessert', 12.00),
            ('Artisanal Chocolate Soufflé', 'Dessert', 14.50),
            ('Old Fashioned Bourbon Reserve', 'Beverage', 18.00),
            ('Sparkling Hibiscus Mocktail', 'Beverage', 9.50)
        ]
        cursor.executemany('INSERT INTO menu (name, category, price) VALUES (?, ?, ?)', sample_menu)
        conn.commit()
        
    conn.close()

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/menu', methods=['GET'])
def get_menu():
    conn = get_db_connection()
    menu_items = conn.execute('SELECT * FROM menu WHERE availability = 1').fetchall()
    conn.close()
    return jsonify([dict(item) for item in menu_items])

@app.route('/api/orders', methods=['GET', 'POST'])
def handle_orders():
    conn = get_db_connection()
    
    if request.method == 'POST':
        data = request.get_json()
        table_number = data.get('table_number')
        items = data.get('items')
        total_price = data.get('total_price')
        
        if not table_number or not items:
            return jsonify({"error": "Missing critical order parameters"}), 400
            
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO orders (table_number, items, total_price) VALUES (?, ?, ?)',
            (table_number, items, total_price)
        )
        conn.commit()
        order_id = cursor.lastrowid
        conn.close()
        return jsonify({"message": "Order dispatched successfully", "order_id": order_id}), 201

    orders = conn.execute('SELECT * FROM orders ORDER BY id DESC').fetchall()
    conn.close()
    return jsonify([dict(order) for order in orders])

@app.route('/api/orders/<int:order_id>', methods=['PATCH'])
def update_order_status(order_id):
    data = request.get_json()
    new_status = data.get('status')
    
    if new_status not in ['PENDING', 'PREPARING', 'SERVED', 'CANCELLED']:
        return jsonify({"error": "Invalid lifecycle status matrix"}), 400
        
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE orders SET status = ? WHERE id = ?', (new_status, order_id))
    conn.commit()
    rows_affected = cursor.rowcount
    conn.close()
    
    if rows_affected == 0:
        return jsonify({"error": "Target sequence tracking ID missing"}), 404
        
    return jsonify({"message": f"Order system successfully updated to {new_status}"})

if __name__ == '__main__':
    init_db()
    app.run(debug=True)