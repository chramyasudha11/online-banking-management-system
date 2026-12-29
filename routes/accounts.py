from flask import Blueprint, abort, render_template, session
from database.db import get_db
from routes.customer import login_required

accounts_bp = Blueprint('accounts', __name__)

@accounts_bp.get('/accounts/<int:account_id>')
@login_required
def account_detail(account_id):
    db = get_db()
    account = db.execute(
        'SELECT id, account_number, account_type, balance_paise, status, created_at '
        'FROM accounts WHERE id = ? AND customer_id = ?',
        (account_id, session['customer_id']),
    ).fetchone()
    if account is None:
        abort(404)
    transactions = db.execute(
        'SELECT id, transaction_type, amount_paise, balance_after_paise, created_at, reference '
        'FROM transactions WHERE account_id = ? ORDER BY id DESC LIMIT 10',
        (account_id,),
    ).fetchall()
    return render_template('account_detail.html', account=account, transactions=transactions)
