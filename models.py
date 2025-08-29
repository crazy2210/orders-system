from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

from app import db

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='employee')  # 'admin' or 'employee'
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, nullable=True)

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def is_admin(self) -> bool:
        return self.role == 'admin'

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None,
        }

class Sale(db.Model):
    __tablename__ = 'sales'
    id = db.Column(db.Integer, primary_key=True)
    contact_info = db.Column(db.String(255), nullable=False)
    contact_method = db.Column(db.String(50), nullable=False)  # WhatsApp, Facebook, Instagram
    product_name = db.Column(db.String(100), nullable=False)
    subscription = db.Column(db.String(50), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # Private, Member
    selling_price = db.Column(db.Float, nullable=False)
    cost_price = db.Column(db.Float, nullable=False)  # sensitive
    customer_email = db.Column(db.String(255), nullable=True)
    expiry_date = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    # Optional foreign key to Account; a sale can be linked to an account if applicable
    account_id = db.Column(db.Integer, db.ForeignKey('accounts.id'), nullable=True)

    def to_dict(self, include_sensitive=False):
        data = {
            'id': self.id,
            'contact_info': self.contact_info,
            'contact_method': self.contact_method,
            'product_name': self.product_name,
            'subscription': self.subscription,
            'type': self.type,
            'customer_email': self.customer_email,
            'expiry_date': self.expiry_date.isoformat() if self.expiry_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'created_by': self.created_by,
        }
        if include_sensitive:
            data.update({
                'selling_price': self.selling_price,
                'cost_price': self.cost_price,
                'profit': round(self.selling_price - self.cost_price, 2),
            })
        else:
            data['selling_price'] = self.selling_price
        return data

class Expense(db.Model):
    __tablename__ = 'expenses'
    id = db.Column(db.Integer, primary_key=True)
    type = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(255), nullable=True)
    amount = db.Column(db.Float, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    def to_dict(self, include_sensitive=True):
        return {
            'id': self.id,
            'type': self.type,
            'description': self.description,
            'amount': self.amount if include_sensitive else None,
            'date': self.date.isoformat() if self.date else None,
            'created_by': self.created_by,
        }

# -------------------------------
# New model: Account
# -------------------------------

class Account(db.Model):
    """
    Represents an account purchased from a supplier/trader. Each account can be
    linked to one or more sales depending on its allowed usage. When the number
    of uses reaches `allowed_uses`, the account is marked inactive and can no
    longer be selected for new sales.
    """

    __tablename__ = 'accounts'

    id = db.Column(db.Integer, primary_key=True)
    # Unique email/username of the account purchased
    email = db.Column(db.String(255), unique=True, nullable=False)
    # Subscription period e.g. '1 Month', '3 Months', '6 Months', 'Lifetime'
    subscription_period = db.Column(db.String(50), nullable=False)
    # Purchase price paid to the trader
    purchase_price = db.Column(db.Float, nullable=False)
    # Name of the supplier/trader
    trader_name = db.Column(db.String(100), nullable=False)
    # Total number of times this account may be used.  For 'Private' orders this is 1,
    # for 'Member' this is 2, and for 'Lifetime' this can be a large number such as
    # 9999 to indicate unlimited usage.
    allowed_uses = db.Column(db.Integer, nullable=False)
    # How many times the account has been used so far
    current_uses = db.Column(db.Integer, default=0)
    # Whether the account is still available for use
    is_active = db.Column(db.Boolean, default=True)
    # Timestamp when the account record was created
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship to sales (backref) not strictly needed but can be helpful
    sales = db.relationship('Sale', backref='account', lazy=True)

    def to_dict(self):
        """Serialize account object to dictionary."""
        return {
            'id': self.id,
            'email': self.email,
            'subscription_period': self.subscription_period,
            'purchase_price': self.purchase_price,
            'trader_name': self.trader_name,
            'allowed_uses': self.allowed_uses,
            'current_uses': self.current_uses,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }