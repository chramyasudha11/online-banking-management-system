import secrets
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from flask import Blueprint, flash, redirect, request, session, url_for
from database.db import get_db
from routes.customer import login_required
from services.notification_service import create_notification

transactions_bp = Blueprint('transactions', __name__)

def amount_to_paise(raw_amount):
    try:
        amount = Decimal(raw_amount).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError):
        return None
    if not amount.is_finite() or amount <= 0 or amount > Decimal('1000000.00'):
        return None
    return int(amount * 100)

def apply_cash_transaction(account_id, customer_id, raw_amount, kind):
    amount = amount_to_paise(raw_amount)
    if amount is None:
        return False, 'Enter an amount between ₹0.01 and ₹10,00,000.00.'
    db = get_db()
    db.execute('BEGIN IMMEDIATE')
    account = db.execute('SELECT id, balance_paise, status FROM accounts WHERE id = ? AND customer_id = ?', (account_id, customer_id)).fetchone()
    if account is None or account['status'] != 'active':
        db.rollback()
        return False, 'The selected account is unavailable.'
    if kind == 'withdrawal' and account['balance_paise'] < amount:
        db.rollback()
        return False, 'Insufficient balance for this withdrawal.'
    new_balance = account['balance_paise'] + amount if kind == 'deposit' else account['balance_paise'] - amount
    db.execute('UPDATE accounts SET balance_paise = ? WHERE id = ?', (new_balance, account_id))
    db.execute('INSERT INTO transactions (account_id, transaction_type, amount_paise, balance_after_paise, reference, description) VALUES (?, ?, ?, ?, ?, ?)', (account_id, kind, amount, new_balance, secrets.token_urlsafe(12), f'Demo {kind}'))
    create_notification(customer_id, f'{kind.title()} completed', f'Your demo {kind} of ₹{amount / 100:.2f} was completed successfully.')
    db.commit()
    return True, f'{kind.title()} completed successfully.'

@transactions_bp.post('/accounts/<int:account_id>/deposit')
@login_required
def deposit(account_id):
    ok, message = apply_cash_transaction(account_id, session['customer_id'], request.form.get('amount', ''), 'deposit')
    flash(message, 'success' if ok else 'error')
    return redirect(url_for('customer.dashboard'))

@transactions_bp.post('/accounts/<int:account_id>/withdraw')
@login_required
def withdraw(account_id):
    ok, message = apply_cash_transaction(account_id, session['customer_id'], request.form.get('amount', ''), 'withdrawal')
    flash(message, 'success' if ok else 'error')
    return redirect(url_for('customer.dashboard'))