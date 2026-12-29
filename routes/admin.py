from functools import wraps
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from database.db import get_db

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        from flask import session
        if session.get('role') != 'admin':
            abort(403)
        return view(*args, **kwargs)
    return wrapped

@admin_bp.get('/')
@admin_required
def dashboard():
    db = get_db()
    customers = db.execute('SELECT id, full_name, email, created_at FROM customers WHERE role = ? ORDER BY id DESC', ('customer',)).fetchall()
    loans = db.execute('SELECT l.id, l.loan_type, l.amount_paise, l.purpose, l.status, l.created_at, c.full_name, c.email FROM loan_applications l JOIN customers c ON c.id = l.customer_id ORDER BY l.id DESC').fetchall()
    return render_template('admin/dashboard.html', customers=customers, loans=loans)

@admin_bp.post('/loans/<int:loan_id>/status')
@admin_required
def update_loan_status(loan_id):
    status = request.form.get('status', '')
    if status not in ('approved', 'rejected'):
        flash('Choose a valid loan decision.', 'error')
    else:
        db = get_db()
        cursor = db.execute('UPDATE loan_applications SET status = ? WHERE id = ? AND status = ?', (status, loan_id, 'pending'))
        db.commit()
        if cursor.rowcount:
            flash(f'Loan application {status}.', 'success')
        else:
            flash('This application was already reviewed or does not exist.', 'error')
    return redirect(url_for('admin.dashboard'))
@admin_bp.post('/customers/<int:customer_id>/account-status')
@admin_required
def update_customer_account_status(customer_id):
    status = request.form.get('status', '')
    if status not in ('active', 'blocked'):
        flash('Choose a valid account status.', 'error')
        return redirect(url_for('admin.dashboard'))
    db = get_db()
    customer = db.execute('SELECT id FROM customers WHERE id = ? AND role = ?', (customer_id, 'customer')).fetchone()
    if customer is None:
        abort(404)
    db.execute('UPDATE accounts SET status = ? WHERE customer_id = ? AND status IN (?, ?)', (status, customer_id, 'active', 'blocked'))
    db.commit()
    flash('Customer accounts updated.', 'success')
    return redirect(url_for('admin.dashboard'))
