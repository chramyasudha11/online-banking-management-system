from functools import wraps
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from database.db import get_db

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def record_admin_action(action, entity_type, entity_id, details=''):
    from flask import session
    db = get_db()
    admin_id = session.get('customer_id')
    if admin_id is not None and db.execute('SELECT 1 FROM customers WHERE id = ?', (admin_id,)).fetchone() is None:
        admin_id = None
    db.execute('INSERT INTO admin_audit_logs (admin_id, action, entity_type, entity_id, details) VALUES (?, ?, ?, ?, ?)', (admin_id, action, entity_type, entity_id, details[:500]))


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
    customer_search = request.args.get('customer_search', '').strip()[:100]
    customers = db.execute(
        'SELECT id, full_name, email, created_at FROM customers WHERE role = ? '
        'AND (? = "" OR full_name LIKE ? OR email LIKE ?) ORDER BY id DESC LIMIT 100',
        ('customer', customer_search, f'%{customer_search}%', f'%{customer_search}%'),
    ).fetchall()
    status_filter = request.args.get('loan_status', '').strip()
    type_filter = request.args.get('loan_type', '').strip()
    loan_clauses = []
    loan_values = []
    if status_filter in ('pending', 'approved', 'rejected'):
        loan_clauses.append('l.status = ?')
        loan_values.append(status_filter)
    if type_filter in ('personal', 'education', 'home', 'vehicle'):
        loan_clauses.append('l.loan_type = ?')
        loan_values.append(type_filter)
    loan_where = (' WHERE ' + ' AND '.join(loan_clauses)) if loan_clauses else ''
    loans = db.execute(
        'SELECT l.id, l.loan_type, l.amount_paise, l.purpose, l.status, l.created_at, c.full_name, c.email '
        'FROM loan_applications l JOIN customers c ON c.id = l.customer_id' + loan_where + ' ORDER BY l.id DESC',
        loan_values,
    ).fetchall()
    loan_counts = db.execute('SELECT status, COUNT(*) AS total FROM loan_applications GROUP BY status').fetchall()
    operations_summary = db.execute("SELECT (SELECT COUNT(*) FROM customers WHERE role = 'customer') AS customers, (SELECT COUNT(*) FROM accounts WHERE status = 'active') AS active_accounts, (SELECT COUNT(*) FROM transactions WHERE transaction_type IN ('deposit','transfer_in')) AS credit_entries, (SELECT COALESCE(SUM(amount_paise),0) FROM transactions WHERE transaction_type IN ('deposit','transfer_in')) AS credited_paise").fetchone()
    return render_template('admin/dashboard.html', customers=customers, loans=loans, loan_counts=loan_counts, operations_summary=operations_summary, status_filter=status_filter, type_filter=type_filter)

@admin_bp.post('/loans/<int:loan_id>/status')
@admin_required
def update_loan_status(loan_id):
    status = request.form.get('status', '')
    if status not in ('approved', 'rejected'):
        flash('Choose a valid loan decision.', 'error')
    else:
        db = get_db()
        application = db.execute('SELECT customer_id FROM loan_applications WHERE id = ? AND status = ?', (loan_id, 'pending')).fetchone()
        cursor = db.execute('UPDATE loan_applications SET status = ? WHERE id = ? AND status = ?', (status, loan_id, 'pending'))
        if cursor.rowcount and application:
            db.execute('INSERT INTO notifications (customer_id, title, message) VALUES (?, ?, ?)', (application['customer_id'], 'Loan application updated', f'Your loan application #{loan_id} was {status}.'))
        db.commit()
        if cursor.rowcount:
            record_admin_action('loan_decision', 'loan_application', loan_id, status)
            db.commit()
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
    cursor = db.execute('UPDATE accounts SET status = ? WHERE customer_id = ? AND status IN (?, ?)', (status, customer_id, 'active', 'blocked'))
    if cursor.rowcount:
        db.execute('INSERT INTO notifications (customer_id, title, message) VALUES (?, ?, ?)', (customer_id, 'Account status updated', f'An administrator changed your eligible demo account status to {status}.'))
    record_admin_action('customer_account_status', 'customer', customer_id, status)
    db.commit()
    flash('Customer accounts updated.', 'success')
    return redirect(url_for('admin.dashboard'))

@admin_bp.get('/transactions')
@admin_required
def transaction_monitor():
    transaction_type = request.args.get('type', '').strip()
    search = request.args.get('search', '').strip()[:80]
    clauses = []
    values = []
    if transaction_type in ('deposit', 'withdrawal', 'transfer_in', 'transfer_out'):
        clauses.append('t.transaction_type = ?')
        values.append(transaction_type)
    if search:
        clauses.append('(c.full_name LIKE ? OR c.email LIKE ? OR a.account_number LIKE ? OR t.reference LIKE ?)')
        values.extend([f'%{search}%'] * 4)
    where = (' WHERE ' + ' AND '.join(clauses)) if clauses else ''
    db = get_db()
    total = db.execute('SELECT COUNT(*) AS total FROM transactions t JOIN accounts a ON a.id = t.account_id JOIN customers c ON c.id = a.customer_id' + where, values).fetchone()['total']
    per_page = 25
    pages = max((total + per_page - 1) // per_page, 1)
    page = min(max(request.args.get('page', 1, type=int) or 1, 1), pages)
    rows = db.execute(
        'SELECT t.id, t.transaction_type, t.amount_paise, t.balance_after_paise, t.reference, t.description, t.created_at, '
        'a.account_number, c.full_name, c.email FROM transactions t JOIN accounts a ON a.id = t.account_id '
        'JOIN customers c ON c.id = a.customer_id' + where + ' ORDER BY t.id DESC LIMIT ? OFFSET ?', [*values, per_page, (page - 1) * per_page]
    ).fetchall()
    return render_template('admin/transactions.html', transactions=rows, transaction_type=transaction_type, search=search, page=page, pages=pages, total=total)

@admin_bp.get('/support')
@admin_required
def support_inbox():
    status_filter = request.args.get('status', '').strip()
    clauses = []
    values = []
    if status_filter in ('open', 'in_progress', 'resolved'):
        clauses.append('t.status = ?')
        values.append(status_filter)
    where = (' WHERE ' + ' AND '.join(clauses)) if clauses else ''
    tickets = get_db().execute('SELECT t.id, t.subject, t.message, t.status, t.admin_response, t.created_at, c.full_name, c.email FROM support_tickets t JOIN customers c ON c.id = t.customer_id' + where + ' ORDER BY CASE t.status WHEN \'open\' THEN 0 WHEN \'in_progress\' THEN 1 ELSE 2 END, t.id DESC', values).fetchall()
    return render_template('admin/support.html', tickets=tickets, status_filter=status_filter)

@admin_bp.post('/support/<int:ticket_id>/update')
@admin_required
def update_support_ticket(ticket_id):
    status = request.form.get('status', '')
    response = request.form.get('admin_response', '').strip()
    if status not in ('open', 'in_progress', 'resolved') or len(response) > 2000:
        flash('Choose a valid status and keep the response under 2,000 characters.', 'error')
    else:
        db = get_db()
        ticket = db.execute('SELECT customer_id FROM support_tickets WHERE id = ?', (ticket_id,)).fetchone()
        cursor = db.execute('UPDATE support_tickets SET status = ?, admin_response = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?', (status, response or None, ticket_id))
        if cursor.rowcount and ticket and response:
            db.execute('INSERT INTO notifications (customer_id, title, message) VALUES (?, ?, ?)', (ticket['customer_id'], 'Support request updated', f'An administrator responded to support request #{ticket_id}.'))
        if cursor.rowcount:
            record_admin_action('support_ticket_update', 'support_ticket', ticket_id, status)
        db.commit()
        if cursor.rowcount:
            flash('Support request updated.', 'success')
        else:
            flash('Support request not found.', 'error')
    return redirect(url_for('admin.support_inbox'))

@admin_bp.get('/audit-log')
@admin_required
def audit_log():
    action_filter = request.args.get('action', '').strip()
    allowed = ('loan_decision', 'customer_account_status', 'support_ticket_update')
    if action_filter not in allowed:
        action_filter = ''
    if action_filter:
        rows = get_db().execute('SELECT l.id, l.action, l.entity_type, l.entity_id, l.details, l.created_at, c.full_name AS admin_name FROM admin_audit_logs l LEFT JOIN customers c ON c.id = l.admin_id WHERE l.action = ? ORDER BY l.id DESC LIMIT 200', (action_filter,)).fetchall()
    else:
        rows = get_db().execute('SELECT l.id, l.action, l.entity_type, l.entity_id, l.details, l.created_at, c.full_name AS admin_name FROM admin_audit_logs l LEFT JOIN customers c ON c.id = l.admin_id ORDER BY l.id DESC LIMIT 200').fetchall()
    return render_template('admin/audit_log.html', entries=rows, action_filter=action_filter)
