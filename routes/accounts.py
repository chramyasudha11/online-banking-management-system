import secrets
import csv
import io
from flask import Blueprint, abort, render_template, session, Response, flash, redirect, request, url_for
from database.db import get_db
from routes.customer import login_required

accounts_bp = Blueprint('accounts', __name__)

@accounts_bp.route('/accounts/<int:account_id>', methods=['GET', 'POST'])
@login_required
def account_detail(account_id):
    db = get_db()
    account = db.execute(
        'SELECT id, account_number, account_type, nickname, balance_paise, status, created_at '
        'FROM accounts WHERE id = ? AND customer_id = ?',
        (account_id, session['customer_id']),
    ).fetchone()
    if account is None:
        abort(404)
    if request.method == 'POST':
        nickname = request.form.get('nickname', '').strip()
        if len(nickname) > 40:
            flash('Account nickname must be 40 characters or fewer.', 'error')
        else:
            db.execute('UPDATE accounts SET nickname = ? WHERE id = ? AND customer_id = ?', (nickname or None, account_id, session['customer_id']))
            db.commit()
            flash('Account nickname updated.', 'success')
            return redirect(url_for('accounts.account_detail', account_id=account_id))
    total = db.execute('SELECT COUNT(*) AS total FROM transactions WHERE account_id = ?', (account_id,)).fetchone()['total']
    per_page = 10
    pages = max((total + per_page - 1) // per_page, 1)
    page = min(max(request.args.get('page', 1, type=int) or 1, 1), pages)
    transactions = db.execute(
        'SELECT id, transaction_type, amount_paise, balance_after_paise, created_at, reference '
        'FROM transactions WHERE account_id = ? ORDER BY id DESC LIMIT ? OFFSET ?',
        (account_id, per_page, (page - 1) * per_page),
    ).fetchall()
    return render_template('account_detail.html', account=account, transactions=transactions, page=page, pages=pages, total=total)

@accounts_bp.get('/accounts/<int:account_id>/statement.csv')
@login_required
def download_account_statement(account_id):
    db = get_db()
    account = db.execute('SELECT account_number FROM accounts WHERE id = ? AND customer_id = ?', (account_id, session['customer_id'])).fetchone()
    if account is None:
        abort(404)
    rows = db.execute('SELECT created_at, transaction_type, description, amount_paise, balance_after_paise, reference FROM transactions WHERE account_id = ? ORDER BY id', (account_id,)).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Date', 'Account', 'Type', 'Description', 'Amount INR', 'Balance INR', 'Reference'])
    for row in rows:
        description = row['description'] or ''
        if description.startswith(('=', '+', '-', '@', '\t', '\r')):
            description = "'" + description
        writer.writerow([row['created_at'], account['account_number'], row['transaction_type'], description, f"{row['amount_paise'] / 100:.2f}", f"{row['balance_after_paise'] / 100:.2f}", row['reference']])
    return Response(output.getvalue(), mimetype='text/csv', headers={'Content-Disposition': f'attachment; filename=account-{account_id}-statement.csv'})

@accounts_bp.post('/accounts/create')
@login_required
def create_account():
    account_type = request.form.get('account_type', 'savings')
    if account_type not in ('savings', 'current'):
        flash('Choose a valid account type.', 'error')
        return redirect(url_for('customer.dashboard'))
    db = get_db()
    db.execute('BEGIN IMMEDIATE')
    account_count = db.execute('SELECT COUNT(*) AS total FROM accounts WHERE customer_id = ? AND status != ?', (session['customer_id'], 'closed')).fetchone()['total']
    if account_count >= 5:
        db.rollback()
        flash('You can have up to five active or blocked demo accounts.', 'error')
        return redirect(url_for('customer.dashboard'))
    account_number = '91' + secrets.token_hex(5).upper()
    db.execute('INSERT INTO accounts (customer_id, account_number, account_type) VALUES (?, ?, ?)', (session['customer_id'], account_number, account_type))
    db.commit()
    flash(f'Your new {account_type} demo account is ready.', 'success')
    return redirect(url_for('customer.dashboard'))

@accounts_bp.post('/accounts/<int:account_id>/close')
@login_required
def close_account(account_id):
    db = get_db()
    db.execute('BEGIN IMMEDIATE')
    account = db.execute('SELECT id, balance_paise, status FROM accounts WHERE id = ? AND customer_id = ?', (account_id, session['customer_id'])).fetchone()
    if account is None:
        db.rollback()
        abort(404)
    if account['status'] != 'active':
        db.rollback()
        flash('Only active accounts can be closed.', 'error')
    elif account['balance_paise'] != 0:
        db.rollback()
        flash('Withdraw or transfer the remaining balance before closing this account.', 'error')
    else:
        db.execute('UPDATE accounts SET status = ? WHERE id = ? AND customer_id = ? AND status = ? AND balance_paise = 0', ('closed', account_id, session['customer_id'], 'active'))
        db.commit()
        flash('The demo account has been closed.', 'success')
    return redirect(url_for('customer.dashboard'))
