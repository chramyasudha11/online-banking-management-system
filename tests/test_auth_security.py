from app import create_app
from database.db import get_db

def test_five_failed_logins_create_temporary_lock(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'lockout.sqlite3'), 'SECRET_KEY': 'test'})
    client = app.test_client()
    client.post('/auth/register', data={'full_name': 'Lockout Customer', 'email': 'lockout@example.com', 'password': 'strong-pass-123'}, follow_redirects=True)
    for _ in range(5):
        response = client.post('/auth/login', data={'email': 'lockout@example.com', 'password': 'wrong-password'})
        assert response.status_code == 200
    blocked = client.post('/auth/login', data={'email': 'lockout@example.com', 'password': 'strong-pass-123'})
    assert blocked.status_code == 429
    with app.app_context():
        attempt = get_db().execute('SELECT failed_attempts, locked_until FROM login_attempts WHERE email = ?', ('lockout@example.com',)).fetchone()
        assert attempt['failed_attempts'] == 5
        assert attempt['locked_until'] is not None

def test_customer_can_change_password_with_current_password(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'password-change.sqlite3'), 'SECRET_KEY': 'test'})
    client = app.test_client()
    client.post('/auth/register', data={'full_name': 'Password Customer', 'email': 'password@example.com', 'password': 'strong-pass-123'}, follow_redirects=True)
    response = client.post('/auth/change-password', data={'current_password': 'strong-pass-123', 'new_password': 'new-strong-456', 'confirm_password': 'new-strong-456'}, follow_redirects=True)
    assert response.status_code == 200
    client.post('/auth/logout')
    login = client.post('/auth/login', data={'email': 'password@example.com', 'password': 'new-strong-456'}, follow_redirects=True)
    assert login.status_code == 200
    assert b'Hello, Password Customer' in login.data
