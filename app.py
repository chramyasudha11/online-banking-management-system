import os
import click
import sqlite3

from flask import Flask, jsonify, render_template
from flask_wtf.csrf import CSRFProtect

from database.db import init_app as init_database
from routes.auth import auth_bp
from routes.customer import customer_bp
from routes.transactions import transactions_bp
from routes.transfers import transfer_bp
from routes.history import history_bp
from routes.beneficiaries import beneficiaries_bp
from routes.loans import loans_bp
from routes.admin import admin_bp
from routes.profile import profile_bp
from routes.accounts import accounts_bp
from database.db import get_db
from routes.calculator import calculator_bp
from routes.support import support_bp
from routes.notifications import notifications_bp
from werkzeug.security import generate_password_hash


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "local-development-key-change-before-deployment"),
        DATABASE=os.environ.get("DATABASE_PATH", os.path.join(app.instance_path, "banking.sqlite3")),
    )

    if test_config:
        app.config.update(test_config)
    app.config.setdefault('WTF_CSRF_ENABLED', not app.testing)
    CSRFProtect(app)

    os.makedirs(app.instance_path, exist_ok=True)
    init_database(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(transfer_bp)
    app.register_blueprint(history_bp)
    app.register_blueprint(beneficiaries_bp)
    app.register_blueprint(loans_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(accounts_bp)
    app.register_blueprint(calculator_bp)
    app.register_blueprint(support_bp)
    app.register_blueprint(notifications_bp)

    def request_is_sensitive(response):
        return response.mimetype == 'text/html' and response.headers.get('Set-Cookie') is not None

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('X-Frame-Options', 'DENY')
        response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
        response.headers.setdefault('Permissions-Policy', 'camera=(), microphone=(), geolocation=()')
        response.headers.setdefault('Cache-Control', 'no-store' if request_is_sensitive(response) else 'no-cache')
        return response

    @app.cli.command('create-admin')
    def create_admin():
        email = click.prompt('Admin email').strip().lower()
        full_name = click.prompt('Admin full name').strip()
        password = click.prompt('Admin password', hide_input=True, confirmation_prompt=True)
        if len(full_name) < 2 or len(password) < 12 or '@' not in email:
            raise click.ClickException('Enter a valid email, name and password of at least 12 characters.')
        db = get_db()
        try:
            db.execute('INSERT INTO customers (full_name, email, password_hash, role) VALUES (?, ?, ?, ?)', (full_name, email, generate_password_hash(password), 'admin'))
            db.commit()
        except sqlite3.IntegrityError as error:
            db.rollback()
            raise click.ClickException('This email is already registered.') from error
        click.echo('Admin account created. Sign in through the normal login page.')

    @app.get("/")
    def home():
        return render_template("home.html")

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "online-banking-management-system"})

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("PORT", 5000)),
        debug=os.environ.get("FLASK_DEBUG") == "1",
    )
