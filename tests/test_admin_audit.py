from app import create_app
from database.db import get_db

def test_admin_actions_are_audited_without_invalid_foreign_keys(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'audit.sqlite3'), 'SECRET_KEY': 'test'})
    customer = app.test_client()
    customer.post('/auth/register', data={'full_name': 'Audit Customer', 'email': 'audit@example.com', 'password': 'strong-pass-123'})
    with app.app_context():
        customer_id = get_db().execute('SELECT id FROM customers WHERE email = ?', ('audit@example.com',)).fetchone()['id']
    admin = app.test_client()
    with admin.session_transaction() as session:
        session['customer_id'] = 999
        session['role'] = 'admin'
    response = admin.post(f'/admin/customers/{customer_id}/account-status', data={'status': 'blocked'}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        entry = get_db().execute('SELECT admin_id, action, entity_type, entity_id, details FROM admin_audit_logs').fetchone()
        assert entry['admin_id'] is None
        assert entry['action'] == 'customer_account_status'
        assert entry['entity_type'] == 'customer'
        assert entry['entity_id'] == customer_id
        assert entry['details'] == 'blocked'
