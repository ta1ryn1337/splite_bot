import sqlite3
import json
from datetime import datetime

class Database:
    def __init__(self):
        self.conn = sqlite3.connect('shop.db', check_same_thread=False)
        self.create_tables()

    def create_tables(self):
        cursor = self.conn.cursor()
        
        # Пользователи
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                balance INTEGER DEFAULT 0,
                referral_code TEXT UNIQUE,
                referred_by INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (referred_by) REFERENCES users (user_id)
            )
        ''')
        
        # Заказы
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                account_type TEXT,
                price INTEGER,
                status TEXT DEFAULT 'pending',
                crypto_invoice_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        # Корзина
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS cart (
                cart_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                account_type TEXT,
                quantity INTEGER DEFAULT 1,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        # Платежи
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS payments (
                payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount INTEGER,
                currency TEXT,
                invoice_id TEXT,
                status TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        self.conn.commit()

    def add_user(self, user_id, username, first_name, referral_code=None, referred_by=None):
        cursor = self.conn.cursor()
        try:
            cursor.execute('''
                INSERT OR IGNORE INTO users (user_id, username, first_name, referral_code, referred_by)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, username, first_name, referral_code, referred_by))
            self.conn.commit()
            return True
        except:
            return False

    def get_user(self, user_id):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        return cursor.fetchone()

    def update_balance(self, user_id, amount):
        cursor = self.conn.cursor()
        cursor.execute('UPDATE users SET balance = balance + ? WHERE user_id = ?', (amount, user_id))
        self.conn.commit()

    def add_to_cart(self, user_id, account_type):
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO cart (user_id, account_type)
            VALUES (?, ?)
        ''', (user_id, account_type))
        self.conn.commit()

    def get_cart(self, user_id):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM cart WHERE user_id = ?', (user_id,))
        return cursor.fetchall()

    def clear_cart(self, user_id):
        cursor = self.conn.cursor()
        cursor.execute('DELETE FROM cart WHERE user_id = ?', (user_id,))
        self.conn.commit()

    def create_order(self, user_id, account_type, price, crypto_invoice_id=None):
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO orders (user_id, account_type, price, crypto_invoice_id)
            VALUES (?, ?, ?, ?)
        ''', (user_id, account_type, price, crypto_invoice_id))
        self.conn.commit()
        return cursor.lastrowid

    def get_orders(self, user_id=None):
        cursor = self.conn.cursor()
        if user_id:
            cursor.execute('SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC', (user_id,))
        else:
            cursor.execute('SELECT * FROM orders ORDER BY created_at DESC')
        return cursor.fetchall()

    def update_order_status(self, order_id, status):
        cursor = self.conn.cursor()
        cursor.execute('UPDATE orders SET status = ? WHERE order_id = ?', (status, order_id))
        self.conn.commit()

    def create_payment(self, user_id, amount, currency, invoice_id, status='pending'):
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO payments (user_id, amount, currency, invoice_id, status)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, amount, currency, invoice_id, status))
        self.conn.commit()
        return cursor.lastrowid

    def update_payment_status(self, invoice_id, status):
        cursor = self.conn.cursor()
        cursor.execute('UPDATE payments SET status = ? WHERE invoice_id = ?', (status, invoice_id))
        self.conn.commit()

    def get_payment_by_invoice(self, invoice_id):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM payments WHERE invoice_id = ?', (invoice_id,))
        return cursor.fetchone()

db = Database()