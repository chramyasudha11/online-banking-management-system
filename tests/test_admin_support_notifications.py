from app import create_app
from database.db import get_db

def test_admin_support_response_notifies_ticket_owner(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'support-response.sqlite3'), 'SECRET_KEY': 'test'})
    customer = app.test_client()
    customer.post('/auth/register', data={'full_name': 'Support Owner', 'email': 'support-owner@example.com', 'password': 'strong-pass-123'}, follow_redirects=True)
    customer.post('/support', data={'subject': 'Need account help', 'message': 'Please review my demo account.'}, follow_redirects=True)
    with app.app_context():
        ticket_id = get_db().execute('SELECT id FROM support_tickets').fetchone()['id']
    admin = app.test_client()
    with admin.session_transaction() as session:
        session['customer_id'] = 999
        session['role'] = 'admin'
    response = admin.post(f'/admin/support/{ticket_id}/update', data={'status': 'in_progress', 'admin_response': 'We are reviewing your request.'}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        notification = get_db().execute("SELECT title, message FROM notifications WHERE customer_id = 1").fetchone()
        assert notification['title'] == 'Support request updated'
        assert f'#{ticket_id}' in notification['message']
        ticket = get_db().execute('SELECT status, admin_response FROM support_tickets WHERE id = ?', (ticket_id,)).fetchone()
        assert ticket['status'] == 'in_progress'
        assert ticket['admin_response'] == 'We are reviewing your request.'
