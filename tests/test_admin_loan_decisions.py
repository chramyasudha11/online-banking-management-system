from app import create_app
from database.db import get_db

def test_admin_can_review_pending_loan_once(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'admin-loan-review.sqlite3'), 'SECRET_KEY': 'test'})
    customer = app.test_client()
    customer.post('/auth/register', data={'full_name': 'Loan Customer', 'email': 'loan@example.com', 'password': 'strong-pass-123'})
    customer.post('/loans', data={'loan_type': 'education', 'amount': '50000', 'purpose': 'University tuition and required course materials'})
    with app.app_context():
        loan_id = get_db().execute('SELECT id FROM loan_applications').fetchone()['id']
    admin = app.test_client()
    with admin.session_transaction() as session:
        session['customer_id'] = 999
        session['role'] = 'admin'
    response = admin.post(f'/admin/loans/{loan_id}/status', data={'status': 'approved'}, follow_redirects=True)
    assert response.status_code == 200
    response = admin.post(f'/admin/loans/{loan_id}/status', data={'status': 'rejected'}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        status = get_db().execute('SELECT status FROM loan_applications WHERE id = ?', (loan_id,)).fetchone()['status']
        assert status == 'approved'

def test_customer_cannot_review_loan_application(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'customer-loan-review.sqlite3'), 'SECRET_KEY': 'test'})
    customer = app.test_client()
    customer.post('/auth/register', data={'full_name': 'Loan Customer', 'email': 'loan@example.com', 'password': 'strong-pass-123'})
    customer.post('/loans', data={'loan_type': 'personal', 'amount': '15000', 'purpose': 'Cover a planned family expense this year'})
    with app.app_context():
        loan_id = get_db().execute('SELECT id FROM loan_applications').fetchone()['id']
    response = customer.post(f'/admin/loans/{loan_id}/status', data={'status': 'approved'})
    assert response.status_code == 403
    with app.app_context():
        status = get_db().execute('SELECT status FROM loan_applications WHERE id = ?', (loan_id,)).fetchone()['status']
        assert status == 'pending'
