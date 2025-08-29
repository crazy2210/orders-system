from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
import os

db = SQLAlchemy()
migrate = Migrate()

def create_app():
    app = Flask(__name__, static_folder='static', template_folder='templates')
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev_secret')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///orders.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    CORS(app, supports_credentials=True)
    db.init_app(app)
    migrate.init_app(app, db)

    # Import models (register with SQLAlchemy)
    from models import User, Sale, Expense, Account  # noqa: F401

    # -----------------------------------------------------------------------------------
    # Ensure database tables are created at start
    #
    # In production environments (e.g. when deploying with gunicorn), the `__main__`
    # section below is not executed.  Without explicitly creating the tables here,
    # a brand‑new Postgres or SQLite database would remain empty until migrations
    # are run manually.  To simplify deployment and guarantee that the application
    # bootstraps itself correctly on the first request, we create all tables as
    # soon as the app is configured.  Calling `db.create_all()` is safe to run
    # multiple times; SQLAlchemy will only create tables that do not already exist.
    with app.app_context():
        db.create_all()

    # Blueprints
    from routes_auth import auth_bp
    from routes_sales import sales_bp
    from routes_expenses import expenses_bp
    from routes_accounts import accounts_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(sales_bp, url_prefix='/api/sales')
    app.register_blueprint(expenses_bp, url_prefix='/api/expenses')
    app.register_blueprint(accounts_bp, url_prefix='/api/accounts')

    @app.route('/')
    def root():
        return send_from_directory(app.static_folder, 'index.html')

    return app

if __name__ == '__main__':
    app = create_app()
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=5000, debug=True)