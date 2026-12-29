from functools import wraps

from flask import Blueprint, redirect, render_template, request, session, url_for

from database.db import get_db

customer_bp = Blueprint("customer", __name__)


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "customer_id" not in session:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped_view


@customer_bp.get("/dashboard")
@login_required
def dashboard():
    status_filter = request.args.get("status", "").strip()
    if status_filter in ("active", "blocked", "closed"):
        accounts = get_db().execute("SELECT id, account_number, account_type, balance_paise, status FROM accounts WHERE customer_id = ? AND status = ? ORDER BY id", (session["customer_id"], status_filter)).fetchall()
    else:
        status_filter = ""
        accounts = get_db().execute("SELECT id, account_number, account_type, balance_paise, status FROM accounts WHERE customer_id = ? ORDER BY id", (session["customer_id"],)).fetchall()
    summary = get_db().execute('SELECT COUNT(*) AS account_count, COALESCE(SUM(balance_paise), 0) AS total_balance_paise FROM accounts WHERE customer_id = ? AND status = ?', (session['customer_id'], 'active')).fetchone()
    return render_template("dashboard.html", accounts=accounts, summary=summary, status_filter=status_filter)
