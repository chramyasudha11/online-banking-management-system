from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from database.db import get_db
from routes.customer import login_required

support_bp = Blueprint('support', __name__)

@support_bp.route('/support', methods=['GET', 'POST'])
@login_required
def tickets():
    db = get_db()
    if request.method == 'POST':
        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()
        if not 5 <= len(subject) <= 100:
            flash('Subject must contain 5 to 100 characters.', 'error')
        elif not 10 <= len(message) <= 2000:
            flash('Message must contain 10 to 2,000 characters.', 'error')
        else:
            db.execute('INSERT INTO support_tickets (customer_id, subject, message) VALUES (?, ?, ?)', (session['customer_id'], subject, message))
            db.commit()
            flash('Your support request has been submitted.', 'success')
            return redirect(url_for('support.tickets'))
    status_filter = request.args.get('status', '').strip()
    search = request.args.get('search', '').strip()[:80]
    clauses = ['customer_id = ?']
    values = [session['customer_id']]
    if status_filter in ('open', 'in_progress', 'resolved'):
        clauses.append('status = ?')
        values.append(status_filter)
    if search:
        clauses.append('subject LIKE ?')
        values.append(f'%{search}%')
    tickets = db.execute('SELECT id, subject, message, status, admin_response, created_at, updated_at FROM support_tickets WHERE ' + ' AND '.join(clauses) + ' ORDER BY id DESC', values).fetchall()
    return render_template('support.html', tickets=tickets, status_filter=status_filter, search=search)


@support_bp.post('/support/<int:ticket_id>/resolve')
@login_required
def resolve_own_ticket(ticket_id):
    db = get_db()
    cursor = db.execute("UPDATE support_tickets SET status = 'resolved', updated_at = CURRENT_TIMESTAMP WHERE id = ? AND customer_id = ? AND status IN ('open', 'in_progress')", (ticket_id, session['customer_id']))
    db.commit()
    if cursor.rowcount:
        flash('Your support request has been marked as resolved.', 'success')
    else:
        flash('That request cannot be updated.', 'error')
    return redirect(url_for('support.tickets'))
