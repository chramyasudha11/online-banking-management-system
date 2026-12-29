from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from database.db import get_db
from routes.customer import login_required

profile_bp = Blueprint('profile', __name__)

@profile_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    db = get_db()
    customer_id = session['customer_id']
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        phone = request.form.get('phone', '').strip() or None
        if len(full_name) < 2 or len(full_name) > 100:
            flash('Name must contain between 2 and 100 characters.', 'error')
        elif phone and (not phone.isdigit() or not 7 <= len(phone) <= 15):
            flash('Enter a phone number containing 7 to 15 digits.', 'error')
        else:
            db.execute('UPDATE customers SET full_name = ?, phone = ? WHERE id = ?', (full_name, phone, customer_id))
            db.commit()
            session['customer_name'] = full_name
            flash('Profile updated successfully.', 'success')
            return redirect(url_for('profile.profile'))
    customer = db.execute('SELECT full_name, email, phone, created_at FROM customers WHERE id = ?', (customer_id,)).fetchone()
    return render_template('profile.html', customer=customer)