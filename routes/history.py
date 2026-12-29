import csv
import io
from flask import Blueprint, Response, render_template, request, session
from database.db import get_db
from routes.customer import login_required

history_bp = Blueprint('history', __name__)

@history_bp.get('/transactions')
@login_required
def transaction_history():
    db = get_db()
    customer_id = session['customer_id']
    transaction_type = request.args.get('type', '').strip()
    account_id = request.args.get('account', '').strip()
    date_from = request.args.get('from', '').strip()
    date_to = request.args.get('to', '').strip()
    reference_search = request.args.get('reference', '').strip()[:80]
    page = request.args.get('page', 1, type=int) or 1
    page = max(page, 1)
    allowed_types = {'deposit', 'withdrawal', 'transfer_in', 'transfer_out'}
    clauses = ['a.customer_id = ?']
    values = [customer_id]
    if transaction_type in allowed_types:
        clauses.append('t.transaction_type = ?')
        values.append(transaction_type)
    if account_id.isdigit():
        clauses.append('a.id = ?')
        values.append(int(account_id))
    from datetime import date
    try:
        if date_from:
            date.fromisoformat(date_from)
        if date_to:
            date.fromisoformat(date_to)
    except ValueError:
        from flask import abort
        abort(400)
    if date_from and date_to and date_from > date_to:
        from flask import abort
        abort(400)
    if date_from:
        clauses.append("date(t.created_at) >= date(?)")
        values.append(date_from)
    if date_to:
        clauses.append("date(t.created_at) <= date(?)")
        values.append(date_to)
    if reference_search:
        clauses.append('t.reference LIKE ?')
        values.append(f'%{reference_search}%')
    where_sql = ' AND '.join(clauses)
    total = db.execute(
        f'SELECT COUNT(*) AS total FROM transactions t JOIN accounts a ON a.id = t.account_id WHERE {where_sql}',
        values,
    ).fetchone()['total']
    per_page = 20
    pages = max((total + per_page - 1) // per_page, 1)
    page = min(page, pages)
    rows = db.execute(
        'SELECT t.id, t.transaction_type, t.amount_paise, t.balance_after_paise, t.reference, t.description, t.created_at, a.account_number '
        f'FROM transactions t JOIN accounts a ON a.id = t.account_id WHERE {where_sql} '
        'ORDER BY t.id DESC LIMIT ? OFFSET ?',
        [*values, per_page, (page - 1) * per_page],
    ).fetchall()
    accounts = db.execute('SELECT id, account_number FROM accounts WHERE customer_id = ? ORDER BY id', (customer_id,)).fetchall()
    filters = {'type': transaction_type, 'account': account_id, 'from': date_from, 'to': date_to, 'reference': reference_search}
    return render_template('transactions.html', transactions=rows, accounts=accounts, filters=filters, page=page, pages=pages, total=total)

@history_bp.get('/transactions/statement.csv')
@login_required
def download_statement():
    from datetime import date
    date_from = request.args.get('from', '').strip()
    date_to = request.args.get('to', '').strip()
    try:
        if date_from:
            date.fromisoformat(date_from)
        if date_to:
            date.fromisoformat(date_to)
    except ValueError:
        from flask import abort
        abort(400)
    clauses = ['a.customer_id = ?']
    values = [session['customer_id']]
    if date_from:
        clauses.append('date(t.created_at) >= date(?)')
        values.append(date_from)
    if date_to:
        clauses.append('date(t.created_at) <= date(?)')
        values.append(date_to)
    rows = get_db().execute(
        'SELECT t.created_at, a.account_number, t.transaction_type, t.description, t.amount_paise, t.balance_after_paise, t.reference '
        'FROM transactions t JOIN accounts a ON a.id = t.account_id WHERE ' + ' AND '.join(clauses) + ' ORDER BY t.id DESC', values
    ).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Date', 'Account', 'Type', 'Description', 'Amount INR', 'Balance INR', 'Reference'])
    for row in rows:
        description = row['description'] or ''
        if description.startswith(('=', '+', '-', '@', '\t', '\r')):
            description = "'" + description
        writer.writerow([row['created_at'], row['account_number'], row['transaction_type'], description, f"{row['amount_paise'] / 100:.2f}", f"{row['balance_after_paise'] / 100:.2f}", row['reference']])
    return Response(output.getvalue(), mimetype='text/csv', headers={'Content-Disposition': 'attachment; filename=banking-statement.csv'})

@history_bp.get('/transactions/<int:transaction_id>')
@login_required
def transaction_receipt(transaction_id):
    row = get_db().execute(
        'SELECT t.id, t.transaction_type, t.amount_paise, t.balance_after_paise, t.reference, t.description, t.created_at, a.account_number '
        'FROM transactions t JOIN accounts a ON a.id = t.account_id '
        'WHERE t.id = ? AND a.customer_id = ?',
        (transaction_id, session['customer_id']),
    ).fetchone()
    if row is None:
        from flask import abort
        abort(404)
    return render_template('transaction_receipt.html', transaction=row)
