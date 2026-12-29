import sqlite3
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from database.db import get_db
from routes.customer import login_required

beneficiaries_bp = Blueprint('beneficiaries', __name__)

@beneficiaries_bp.route('/beneficiaries', methods=['GET', 'POST'])
@login_required
def manage_beneficiaries():
    db = get_db()
    customer_id = session['customer_id']
    if request.method == 'POST':
        name = request.form.get('display_name', '').strip()
        account_number = request.form.get('account_number', '').strip().upper()
        target = db.execute('SELECT id, customer_id FROM accounts WHERE account_number = ? AND status = ?', (account_number, 'active')).fetchone()
        if len(name) < 2 or not account_number:
            flash('Enter a name and a valid account number.', 'error')
        elif target is None:
            flash('No active demo account was found with that number.', 'error')
        elif target['customer_id'] == customer_id:
            flash('You cannot add your own account as a beneficiary.', 'error')
        else:
            try:
                db.execute('INSERT INTO beneficiaries (customer_id, display_name, account_number) VALUES (?, ?, ?)', (customer_id, name, account_number))
                db.commit()
                flash('Beneficiary added.', 'success')
            except sqlite3.IntegrityError:
                db.rollback()
                flash('This beneficiary is already saved.', 'error')
        return redirect(url_for('beneficiaries.manage_beneficiaries'))
    rows = db.execute('SELECT id, display_name, account_number, created_at FROM beneficiaries WHERE customer_id = ? ORDER BY display_name', (customer_id,)).fetchall()
    return render_template('beneficiaries.html', beneficiaries=rows)

@beneficiaries_bp.post('/beneficiaries/<int:beneficiary_id>/delete')
@login_required
def delete_beneficiary(beneficiary_id):
    db = get_db()
    db.execute('DELETE FROM beneficiaries WHERE id = ? AND customer_id = ?', (beneficiary_id, session['customer_id']))
    db.commit()
    flash('Beneficiary removed.', 'success')
    return redirect(url_for('beneficiaries.manage_beneficiaries'))