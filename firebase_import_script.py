#!/usr/bin/env python3
"""
Firebase Data Import Script
===========================

This script helps import data from Firebase Firestore JSON export
into the current order management system database.

Requirements:
- Firebase JSON export file
- Access to the order management system database

Usage:
    python firebase_import_script.py --json-file firebase_export.json
"""

import json
import sqlite3
import argparse
import sys
from datetime import datetime
import hashlib

def hash_password(password):
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def parse_firebase_date(date_str):
    """Parse Firebase timestamp to SQLite datetime format"""
    try:
        # Handle different Firebase date formats
        if isinstance(date_str, dict) and '_seconds' in date_str:
            # Firebase Timestamp object
            return datetime.fromtimestamp(date_str['_seconds']).strftime('%Y-%m-%d %H:%M:%S')
        elif isinstance(date_str, str):
            # ISO string format
            if 'T' in date_str:
                return datetime.fromisoformat(date_str.replace('Z', '+00:00')).strftime('%Y-%m-%d %H:%M:%S')
            else:
                return date_str
        else:
            return datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    except:
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

def import_firebase_data(json_file_path, db_path='instance/database.db'):
    """Import Firebase data into SQLite database"""
    
    print(f"🔄 بدء استيراد البيانات من {json_file_path}")
    
    # Read Firebase JSON export
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            firebase_data = json.load(f)
        print(f"✅ تم قراءة ملف JSON بنجاح")
    except Exception as e:
        print(f"❌ خطأ في قراءة ملف JSON: {e}")
        return False
    
    # Connect to SQLite database
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        print(f"✅ تم الاتصال بقاعدة البيانات")
    except Exception as e:
        print(f"❌ خطأ في الاتصال بقاعدة البيانات: {e}")
        return False
    
    imported_sales = 0
    imported_expenses = 0
    imported_users = 0
    
    try:
        # Import Sales/Orders data
        if 'orders' in firebase_data or 'sales' in firebase_data:
            orders_data = firebase_data.get('orders', firebase_data.get('sales', {}))
            
            for order_id, order_data in orders_data.items():
                try:
                    # Map Firebase fields to database fields
                    contact_info = order_data.get('contactInfo', order_data.get('contact_info', ''))
                    contact_method = order_data.get('contactMethod', order_data.get('contact_method', 'WhatsApp'))
                    product_name = order_data.get('productName', order_data.get('product_name', ''))
                    subscription = order_data.get('subscription', order_data.get('duration', '1 Month'))
                    order_type = order_data.get('type', order_data.get('membership_type', 'Private'))
                    selling_price = float(order_data.get('sellingPrice', order_data.get('selling_price', 0)))
                    cost_price = float(order_data.get('costPrice', order_data.get('cost_price', 0)))
                    customer_email = order_data.get('customerEmail', order_data.get('customer_email', ''))
                    created_by = order_data.get('createdBy', order_data.get('created_by', 'admin'))
                    
                    # Parse date
                    date_created = parse_firebase_date(order_data.get('dateCreated', order_data.get('date', {})))
                    
                    # Calculate expiry date (assuming 1 month for now)
                    expiry_date = None
                    if 'month' in subscription.lower():
                        try:
                            months = int(subscription.split()[0])
                            from datetime import timedelta
                            created_dt = datetime.strptime(date_created, '%Y-%m-%d %H:%M:%S')
                            expiry_dt = created_dt + timedelta(days=30 * months)
                            expiry_date = expiry_dt.strftime('%Y-%m-%d %H:%M:%S')
                        except:
                            pass
                    
                    # Determine status
                    status = 'Active'
                    if expiry_date:
                        if datetime.strptime(expiry_date, '%Y-%m-%d %H:%M:%S') < datetime.now():
                            status = 'Expired'
                    
                    # Calculate profit
                    profit = selling_price - cost_price
                    
                    # Insert into database
                    cursor.execute('''
                        INSERT INTO sale (
                            contact_info, contact_method, product_name, subscription,
                            type, selling_price, cost_price, profit, customer_email,
                            date, expiry_date, status, created_by
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        contact_info, contact_method, product_name, subscription,
                        order_type, selling_price, cost_price, profit, customer_email,
                        date_created, expiry_date, status, created_by
                    ))
                    
                    imported_sales += 1
                    
                except Exception as e:
                    print(f"⚠️ خطأ في استيراد الطلب {order_id}: {e}")
                    continue
        
        # Import Expenses data
        if 'expenses' in firebase_data:
            expenses_data = firebase_data.get('expenses', {})
            
            for expense_id, expense_data in expenses_data.items():
                try:
                    expense_type = expense_data.get('type', expense_data.get('category', 'عام'))
                    description = expense_data.get('description', expense_data.get('note', ''))
                    amount = float(expense_data.get('amount', 0))
                    created_by = expense_data.get('createdBy', expense_data.get('created_by', 'admin'))
                    
                    # Parse date
                    date_created = parse_firebase_date(expense_data.get('dateCreated', expense_data.get('date', {})))
                    
                    # Insert into database
                    cursor.execute('''
                        INSERT INTO expense (type, description, amount, date, created_by)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (expense_type, description, amount, date_created, created_by))
                    
                    imported_expenses += 1
                    
                except Exception as e:
                    print(f"⚠️ خطأ في استيراد المصروف {expense_id}: {e}")
                    continue
        
        # Import Users data (if available)
        if 'users' in firebase_data:
            users_data = firebase_data.get('users', {})
            
            for user_id, user_data in users_data.items():
                try:
                    username = user_data.get('username', user_data.get('name', user_id))
                    email = user_data.get('email', f"{username}@example.com")
                    role = user_data.get('role', 'employee')
                    
                    # Generate a default password (user should change it)
                    default_password = f"{username}123"
                    password_hash = hash_password(default_password)
                    
                    # Check if user already exists
                    cursor.execute('SELECT id FROM user WHERE username = ?', (username,))
                    if cursor.fetchone() is None:
                        cursor.execute('''
                            INSERT INTO user (username, email, password_hash, role)
                            VALUES (?, ?, ?, ?)
                        ''', (username, email, password_hash, role))
                        
                        imported_users += 1
                        print(f"👤 تم إنشاء المستخدم: {username} (كلمة المرور: {default_password})")
                    
                except Exception as e:
                    print(f"⚠️ خطأ في استيراد المستخدم {user_id}: {e}")
                    continue
        
        # Commit changes
        conn.commit()
        
        print(f"\n🎉 تم الانتهاء من الاستيراد بنجاح!")
        print(f"📊 الإحصائيات:")
        print(f"   • الطلبات المستوردة: {imported_sales}")
        print(f"   • المصروفات المستوردة: {imported_expenses}")
        print(f"   • المستخدمين المستوردين: {imported_users}")
        
        return True
        
    except Exception as e:
        print(f"❌ خطأ عام في الاستيراد: {e}")
        conn.rollback()
        return False
        
    finally:
        conn.close()

def main():
    parser = argparse.ArgumentParser(description='استيراد البيانات من Firebase إلى نظام إدارة الطلبات')
    parser.add_argument('--json-file', required=True, help='مسار ملف JSON المُصدر من Firebase')
    parser.add_argument('--db-path', default='instance/database.db', help='مسار قاعدة البيانات (افتراضي: instance/database.db)')
    
    args = parser.parse_args()
    
    print("🔥 أداة استيراد البيانات من Firebase")
    print("=" * 50)
    
    success = import_firebase_data(args.json_file, args.db_path)
    
    if success:
        print("\n✅ تم الاستيراد بنجاح! يمكنك الآن استخدام النظام مع البيانات المستوردة.")
        sys.exit(0)
    else:
        print("\n❌ فشل في الاستيراد. يرجى مراجعة الأخطاء أعلاه.")
        sys.exit(1)

if __name__ == '__main__':
    main()

