from app import create_app
from database.db import get_db

def register(client, name, email):
    client.post('/auth/register', data={'full_name': name, 'email': email, 'password': 'strong-pass-123'}, follow_redirects=True)

def test_customer_support_history_is_private(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'support.sqlite3'), 'SECRET_KEY': 'test'})
    owner = app.test_client()
    visitor = app.test_client()
    register(owner, 'Ticket Owner', 'owner@example.com')
    register(visitor, 'Ticket Visitor', 'visitor@example.com')
    owner.post('/support', data={'subject': 'Private account question', 'message': 'Please help with my demo account.'}, follow_redirects=True)
    response = visitor.get('/support')
    assert response.status_code == 200
    assert b'Private account question' not in response.data
    with app.app_context():
        ticket = get_db().execute('SELECT id, status FROM support_tickets').fetchone()
        assert ticket['status'] == 'open'
    visitor.post(f'/support/{ticket["id"]}/resolve')
    with app.app_context():
        saved = get_db().execute('SELECT status FROM support_tickets WHERE id = ?', (ticket['id'],)).fetchone()
        assert saved['status'] == 'open'
