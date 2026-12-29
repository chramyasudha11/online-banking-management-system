import re
import secrets
import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import get_db

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def valid_email(email):
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if len(full_name) < 2:
            flash("Enter your full name.", "error")
        elif not valid_email(email):
            flash("Enter a valid email address.", "error")
        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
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
        customer = get_db().execute(
            "SELECT id, full_name, password_hash, role FROM customers WHERE email = ?",
            (email,),
        ).fetchone()

        if customer and check_password_hash(customer["password_hash"], password):
            session.clear()
            session["customer_id"] = customer["id"]
            session["customer_name"] = customer["full_name"]
            session["role"] = customer["role"]
            return redirect(url_for("customer.dashboard"))

        flash("Email or password is incorrect.", "error")

    return render_template("login.html")


@auth_bp.post("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("auth.login"))
