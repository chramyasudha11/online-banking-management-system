from app import create_app
from database.db import get_db

def register(client, name, email):
    client.post('/auth/register', data={'full_name': name, 'email': email, 'password': 'strong-pass-123'}, follow_redirects=True)

def test_account_nickname_is_customer_scoped_and_length_limited(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'nickname.sqlite3'), 'SECRET_KEY': 'test'})
    owner = app.test_client()
    other = app.test_client()
    register(owner, 'Nickname Owner', 'nick-owner@example.com')
    register(other, 'Nickname Other', 'nick-other@example.com')
    with app.app_context():
        account_id = get_db().execute('SELECT id FROM accounts WHERE customer_id = 1').fetchone()['id']
    response = owner.post(f'/accounts/{account_id}', data={'nickname': 'Emergency Fund'}, follow_redirects=True)
    assert response.status_code == 200
    assert b'Emergency Fund' in response.data
    invalid = owner.post(f'/accounts/{account_id}', data={'nickname': 'x' * 41}, follow_redirects=True)
    assert b'40 characters or fewer' in invalid.data
    forbidden = other.get(f'/accounts/{account_id}')
    assert forbidden.status_code == 404
    with app.app_context():
        saved = get_db().execute('SELECT nickname FROM accounts WHERE id = ?', (account_id,)).fetchone()['nickname']
        assert saved == 'Emergency Fund'
