import csv
import io
from flask import Blueprint, Response, render_template, session
from database.db import get_db
from routes.customer import login_required

history_bp = Blueprint('history', __name__)

@history_bp.get('/transactions')
@login_required
def transaction_history():
    rows = get_db().execute(
        'SELECT t.id, t.transaction_type, t.amount_paise, t.balance_after_paise, t.reference, t.description, t.created_at, a.account_number '
        'FROM transactions t JOIN accounts a ON a.id = t.account_id '
        'WHERE a.customer_id = ? ORDER BY t.id DESC LIMIT 100',
        (session['customer_id'],)
    ).fetchall()
    return render_template('transactions.html', transactions=rows)
@history_bp.get('/transactions/statement.csv')
@login_required
def download_statement():
    rows = get_db().execute(
        'SELECT t.created_at, a.account_number, t.transaction_type, t.description, t.amount_paise, t.balance_after_paise, t.reference '
        'FROM transactions t JOIN accounts a ON a.id = t.account_id '
        'WHERE a.customer_id = ? ORDER BY t.id DESC',
        (session['customer_id'],)
    ).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Date', 'Account', 'Type', 'Description', 'Amount INR', 'Balance INR', 'Reference'])
    for row in rows:
        writer.writerow([row['created_at'], row['account_number'], row['transaction_type'], row['description'] or '', f"{row['amount_paise'] / 100:.2f}", f"{row['balance_after_paise'] / 100:.2f}", row['reference']])
    return Response(output.getvalue(), mimetype='text/csv', headers={'Content-Disposition': 'attachment; filename=banking-statement.csv'})