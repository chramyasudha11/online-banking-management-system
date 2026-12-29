from flask import Blueprint, render_template, session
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