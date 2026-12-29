import secrets
from decimal import Decimal, InvalidOperation
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from database.db import get_db
from routes.customer import login_required
from services.notification_service import create_notification

transfer_bp = Blueprint('transfer', __name__)

def parse_amount(raw):
    try:
        value = Decimal(raw).quantize(Decimal('0.01'))
    except (InvalidOperation, TypeError):
        return None
    if not value.is_finite() or value <= 0 or value > Decimal('1000000.00'):
        return None
    return int(value * 100)

@transfer_bp.route('/transfer', methods=['GET', 'POST'])
@login_required
def transfer():
    db = get_db()
    customer_id = session['customer_id']
    accounts = db.execute('SELECT id, account_number, balance_paise FROM accounts WHERE customer_id = ? AND status = ? ORDER BY id', (customer_id, 'active')).fetchall()
    beneficiaries = db.execute('SELECT display_name, account_number FROM beneficiaries WHERE customer_id = ? ORDER BY display_name', (customer_id,)).fetchall()
    if request.method == 'POST':
        source_id = request.form.get('source_account', type=int)
        target_number = request.form.get('destination_account', '').strip().upper()
        note = request.form.get('note', '').strip()
        amount = parse_amount(request.form.get('amount', ''))
        if len(note) > 120:
            flash('Transfer note must be 120 characters or fewer.', 'error')
        elif amount is None:
            flash('Enter a valid transfer amount.', 'error')
        elif not source_id or not target_number:
            flash('Choose a source account and enter the destination account number.', 'error')
        else:
            db.execute('BEGIN IMMEDIATE')
            daily_total = db.execute("SELECT COALESCE(SUM(t.amount_paise), 0) AS total FROM transactions t JOIN accounts a ON a.id = t.account_id WHERE a.customer_id = ? AND t.transaction_type = 'transfer_out' AND date(t.created_at) = date('now')", (customer_id,)).fetchone()['total']
            if daily_total + amount > 10000000:
                db.rollback()
                flash('The daily demo transfer limit of ₹1,00,000 has been reached.', 'error')
                return render_template('transfer.html', accounts=accounts, beneficiaries=beneficiaries)
            source = db.execute('SELECT id, balance_paise FROM accounts WHERE id = ? AND customer_id = ? AND status = ?', (source_id, customer_id, 'active')).fetchone()
            target = db.execute('SELECT id, customer_id, balance_paise FROM accounts WHERE account_number = ? AND status = ?', (target_number, 'active')).fetchone()
            if source is None or target is None or source['id'] == target['id']:
                db.rollback()
                flash('The selected accounts are not valid for this transfer.', 'error')
            elif source['balance_paise'] < amount:
                db.rollback()
                flash('Insufficient balance for this transfer.', 'error')
            else:
                source_balance = source['balance_paise'] - amount
                target_balance = target['balance_paise'] + amount
                transfer_reference = secrets.token_urlsafe(12)
                source_reference = secrets.token_urlsafe(12)
                target_reference = secrets.token_urlsafe(12)
                db.execute('UPDATE accounts SET balance_paise = ? WHERE id = ?', (source_balance, source['id']))
                db.execute('UPDATE accounts SET balance_paise = ? WHERE id = ?', (target_balance, target['id']))
                db.execute('INSERT INTO transactions (account_id, transaction_type, amount_paise, balance_after_paise, reference, transfer_reference, description) VALUES (?, ?, ?, ?, ?, ?, ?)', (source['id'], 'transfer_out', amount, source_balance, source_reference, transfer_reference, f'Transfer to {target_number}' + (f' · {note}' if note else '')))
                db.execute('INSERT INTO transactions (account_id, transaction_type, amount_paise, balance_after_paise, reference, transfer_reference, description) VALUES (?, ?, ?, ?, ?, ?, ?)', (target['id'], 'transfer_in', amount, target_balance, target_reference, transfer_reference, (f'Incoming demo transfer · {note}' if note else 'Incoming demo transfer'))
                create_notification(customer_id, 'Transfer sent', f'Your demo transfer of ₹{amount / 100:.2f} was sent to {target_number}.')
                create_notification(target['customer_id'], 'Transfer received', f'You received a demo transfer of ₹{amount / 100:.2f}.')
                db.commit()
                flash('Demo transfer completed successfully.', 'success')
                return redirect(url_for('customer.dashboard'))
    return render_template('transfer.html', accounts=accounts, beneficiaries=beneficiaries)