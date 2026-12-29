
from app import create_app
from database.db import get_db

def test_admin_can_block_customer_accounts_and_customer_cannot_access_admin(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'admin-controls.sqlite3'), 'SECRET_KEY': 'test'})
    customer = app.test_client()
    customer.post('/auth/register', data={'full_name': 'Test Customer', 'email': 'test@example.com', 'password': 'strong-pass-123'})
    with app.app_context():
        customer_id = get_db().execute('SELECT id FROM customers WHERE email = ?', ('test@example.com',)).fetchone()['id']
    assert customer.get('/admin/').status_code == 403
    admin = app.test_client()
    with admin.session_transaction() as session:
        session['customer_id'] = 999
        session['role'] = 'admin'
    response = admin.post(f'/admin/customers/{customer_id}/account-status', data={'status': 'blocked'}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        status = get_db().execute('SELECT status FROM accounts WHERE customer_id = ?', (customer_id,)).fetchone()['status']
        assert status == 'blocked'

def test_admin_cannot_update_nonexistent_customer(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'admin-missing.sqlite3'), 'SECRET_KEY': 'test'})
    admin = app.test_client()
    with admin.session_transaction() as session:
        session['customer_id'] = 1
        session['role'] = 'admin'
    response = admin.post('/admin/customers/999/account-status', data={'status': 'blocked'})
    assert response.status_code == 404
