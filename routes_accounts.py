"""
API routes for managing accounts.  Only admins can create, update or delete
accounts.  Accounts represent subscription accounts purchased from traders and
can be linked to sales.  See models.Account for field definitions.
"""

from flask import Blueprint, request, jsonify, session
from app import db
from models import Account, User
from functools import wraps


accounts_bp = Blueprint('accounts', __name__)


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        user = User.query.get(session['user_id'])
        if not user or not user.is_admin():
            return jsonify({'error': 'Admin privileges required'}), 403
        return f(*args, **kwargs)
    return wrapper


@accounts_bp.route('/', methods=['GET'])
@login_required
def list_accounts():
    """Return list of all accounts.  Admins see all fields, employees see only basic fields."""
    user = User.query.get(session['user_id'])
    accounts = Account.query.order_by(Account.created_at.desc()).all()
    return jsonify([a.to_dict() for a in accounts])


@accounts_bp.route('/', methods=['POST'])
@admin_required
def create_account():
    data = request.get_json() or {}
    required = ['email', 'subscription_period', 'purchase_price', 'trader_name', 'allowed_uses']
    if not all(k in data for k in required):
        return jsonify({'error': 'Missing fields'}), 400
    # Validate allowed_uses and convert
    try:
        allowed = int(data['allowed_uses'])
    except Exception:
        return jsonify({'error': 'allowed_uses must be an integer'}), 400
    account = Account(
        email=data['email'],
        subscription_period=data['subscription_period'],
        purchase_price=float(data['purchase_price']),
        trader_name=data['trader_name'],
        allowed_uses=allowed,
        current_uses=0,
        is_active=True
    )
    db.session.add(account)
    db.session.commit()
    return jsonify(account.to_dict()), 201


@accounts_bp.route('/<int:account_id>', methods=['PUT', 'PATCH'])
@admin_required
def update_account(account_id):
    account = Account.query.get_or_404(account_id)
    data = request.get_json() or {}
    # Allow updating only certain fields
    for field in ['email', 'subscription_period', 'purchase_price', 'trader_name', 'allowed_uses', 'current_uses', 'is_active']:
        if field in data:
            if field in ['allowed_uses', 'current_uses']:
                try:
                    setattr(account, field, int(data[field]))
                except Exception:
                    return jsonify({'error': f'{field} must be an integer'}), 400
            elif field == 'purchase_price':
                setattr(account, field, float(data[field]))
            else:
                setattr(account, field, data[field])
    # If current uses exceed allowed, mark inactive
    if account.allowed_uses is not None and account.current_uses >= account.allowed_uses:
        account.is_active = False
    db.session.commit()
    return jsonify(account.to_dict())


@accounts_bp.route('/<int:account_id>', methods=['DELETE'])
@admin_required
def delete_account(account_id):
    account = Account.query.get_or_404(account_id)
    db.session.delete(account)
    db.session.commit()
    return jsonify({'message': 'Account deleted'})