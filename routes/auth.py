import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from routes.customer import login_required
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import get_db

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def valid_email(email):
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email))

def valid_password(password):
    return (
        len(password) >= 8
        and any(character.isalpha() for character in password)
        and any(character.isdigit() for character in password)
    )


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip() or None
        password = request.form.get("password", "")

        if len(full_name) < 2:
            flash("Enter your full name.", "error")
        elif not valid_email(email):
            flash("Enter a valid email address.", "error")
        elif not valid_password(password):
            flash("Password must contain at least 8 characters, including a letter and a number.", "error")
        else:
            db = get_db()
            account_number = "91" + secrets.token_hex(5).upper()
            try:
                cursor = db.execute(
                    "INSERT INTO customers (full_name, email, phone, password_hash) VALUES (?, ?, ?, ?)",
                    (full_name, email, phone, generate_password_hash(password)),
                )
                customer_id = cursor.lastrowid
                db.execute(
                    "INSERT INTO accounts (customer_id, account_number, account_type) VALUES (?, ?, 'savings')",
                    (customer_id, account_number),
                )
                db.commit()
                session.clear()
                session["customer_id"] = customer_id
                session["customer_name"] = full_name
                session["role"] = "customer"
                flash("Your demo account has been created.", "success")
                return redirect(url_for("customer.dashboard"))
            except sqlite3.IntegrityError:
                db.rollback()
                flash("An account with this email already exists.", "error")

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        db = get_db()
        now = datetime.now(timezone.utc)
        attempt = db.execute('SELECT failed_attempts, locked_until FROM login_attempts WHERE email = ?', (email,)).fetchone()
        if attempt and attempt['locked_until']:
            try:
                locked_until = datetime.fromisoformat(attempt['locked_until'])
            except ValueError:
                locked_until = now
            if locked_until > now:
                flash('Too many failed attempts. Try again after the temporary lock expires.', 'error')
                return render_template('login.html'), 429
            db.execute('DELETE FROM login_attempts WHERE email = ?', (email,))
            db.commit()
            attempt = None
        customer = db.execute(
            "SELECT id, full_name, password_hash, role FROM customers WHERE email = ?",
            (email,),
        ).fetchone()

        if customer and check_password_hash(customer["password_hash"], password):
            db.execute('DELETE FROM login_attempts WHERE email = ?', (email,))
            db.commit()
            session.clear()
            session["customer_id"] = customer["id"]
            session["customer_name"] = customer["full_name"]
            session["role"] = customer["role"]
            return redirect(url_for("customer.dashboard"))

        failures = (attempt['failed_attempts'] if attempt else 0) + 1
        locked_until = (now + timedelta(minutes=15)).isoformat(timespec='seconds') if failures >= 5 else None
        db.execute(
            'INSERT INTO login_attempts (email, failed_attempts, locked_until, updated_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP) '
            'ON CONFLICT(email) DO UPDATE SET failed_attempts = excluded.failed_attempts, locked_until = excluded.locked_until, updated_at = CURRENT_TIMESTAMP',
            (email, failures, locked_until),
        )
        db.commit()
        flash("Email or password is incorrect.", "error")

    return render_template("login.html")


@auth_bp.post("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("auth.login"))

@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        customer = get_db().execute('SELECT password_hash FROM customers WHERE id = ?', (session['customer_id'],)).fetchone()
        if customer is None or not check_password_hash(customer['password_hash'], current_password):
            flash('Current password is incorrect.', 'error')
        elif not valid_password(new_password):
            flash('New password must contain at least 8 characters, including a letter and a number.', 'error')
        elif new_password != confirm_password:
            flash('New password and confirmation do not match.', 'error')
        elif check_password_hash(customer['password_hash'], new_password):
            flash('Choose a password different from your current password.', 'error')
        else:
            db = get_db()
            db.execute('UPDATE customers SET password_hash = ? WHERE id = ?', (generate_password_hash(new_password), session['customer_id']))
            db.commit()
            flash('Your password has been changed.', 'success')
            return redirect(url_for('profile.profile'))
    return render_template('change_password.html')
