from decimal import Decimal, InvalidOperation
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from database.db import get_db
from routes.customer import login_required

loans_bp = Blueprint('loans', __name__)

@loans_bp.route('/loans', methods=['GET', 'POST'])
@login_required
def loan_applications():
    db = get_db()
    if request.method == 'POST':
        loan_type = request.form.get('loan_type', '')
        purpose = request.form.get('purpose', '').strip()
        try:
            amount_value = Decimal(request.form.get('amount', ''))
            amount = int(amount_value.quantize(Decimal('0.01')) * 100) if amount_value.is_finite() else 0
        except (InvalidOperation, ValueError, TypeError, OverflowError):
            amount = 0
        if loan_type not in ('personal', 'education', 'home', 'vehicle'):
            flash('Choose a valid loan type.', 'error')
        elif amount < 100000 or amount > 500000000:
            flash('Loan amount must be between ₹1,000 and ₹50,00,000.', 'error')
        elif len(purpose) < 10 or len(purpose) > 500:
            flash('Describe the loan purpose in 10 to 500 characters.', 'error')
        else:
            db.execute('INSERT INTO loan_applications (customer_id, loan_type, amount_paise, purpose) VALUES (?, ?, ?, ?)', (session['customer_id'], loan_type, amount, purpose))
            db.commit()
            flash('Your loan application has been submitted for review.', 'success')
            return redirect(url_for('loans.loan_applications'))
    status_filter = request.args.get('status', '').strip()
    if status_filter in ('pending', 'approved', 'rejected'):
        applications = db.execute('SELECT id, loan_type, amount_paise, purpose, status, created_at FROM loan_applications WHERE customer_id = ? AND status = ? ORDER BY id DESC', (session['customer_id'], status_filter)).fetchall()
    else:
        status_filter = ''
        applications = db.execute('SELECT id, loan_type, amount_paise, purpose, status, created_at FROM loan_applications WHERE customer_id = ? ORDER BY id DESC', (session['customer_id'],)).fetchall()
    return render_template('loans.html', applications=applications, status_filter=status_filter)

@loans_bp.get('/loans/<int:loan_id>')
@login_required
def loan_application_detail(loan_id):
    from flask import abort
    application = get_db().execute('SELECT id, loan_type, amount_paise, purpose, status, created_at FROM loan_applications WHERE id = ? AND customer_id = ?', (loan_id, session['customer_id'])).fetchone()
    if application is None:
        abort(404)
    return render_template('loan_detail.html', application=application)
