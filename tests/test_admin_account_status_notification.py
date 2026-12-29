from app import create_app
from database.db import get_db

def test_admin_account_status_change_notifies_customer(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'account-status-notice.sqlite3'), 'SECRET_KEY': 'test'})
    customer = app.test_client()
    customer.post('/auth/register', data={'full_name': 'Status Customer', 'email': 'status-customer@example.com', 'password': 'strong-pass-123'}, follow_redirects=True)
    admin = app.test_client()
    with admin.session_transaction() as session:
        session['customer_id'] = 999
        session['role'] = 'admin'
    response = admin.post('/admin/customers/1/account-status', data={'status': 'blocked'}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        account = get_db().execute('SELECT status FROM accounts WHERE customer_id = 1').fetchone()
        notification = get_db().execute('SELECT title, message FROM notifications WHERE customer_id = 1').fetchone()
        assert account['status'] == 'blocked'
        assert notification['title'] == 'Account status updated'
        assert 'blocked' in notification['message']
