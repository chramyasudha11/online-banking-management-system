from app import create_app
from database.db import get_db

def test_customer_cannot_open_more_than_five_non_closed_accounts(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'account-limit.sqlite3'), 'SECRET_KEY': 'test'})
    client = app.test_client()
    client.post('/auth/register', data={'full_name': 'Account Limit', 'email': 'limit@example.com', 'password': 'strong-pass-123'}, follow_redirects=True)
    for _ in range(4):
        response = client.post('/accounts/create', data={'account_type': 'savings'}, follow_redirects=True)
        assert response.status_code == 200
    with app.app_context():
        assert get_db().execute('SELECT COUNT(*) FROM accounts WHERE customer_id = 1').fetchone()[0] == 5
    response = client.post('/accounts/create', data={'account_type': 'current'}, follow_redirects=True)
    assert b'up to five' in response.data
    with app.app_context():
        assert get_db().execute('SELECT COUNT(*) FROM accounts WHERE customer_id = 1').fetchone()[0] == 5
