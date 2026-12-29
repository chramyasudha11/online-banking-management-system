from app import create_app
from database.db import get_db

def test_login_is_temporarily_locked_after_five_failed_attempts(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'login-lockout.sqlite3'), 'SECRET_KEY': 'test'})
    client = app.test_client()
    client.post('/auth/register', data={'full_name': 'Login Customer', 'email': 'login@example.com', 'password': 'strong-pass-123'})
    for _ in range(5):
        response = client.post('/auth/login', data={'email': 'login@example.com', 'password': 'wrong-password'})
        assert response.status_code == 200
    response = client.post('/auth/login', data={'email': 'login@example.com', 'password': 'strong-pass-123'})
    assert response.status_code == 429
    with app.app_context():
        attempt = get_db().execute('SELECT failed_attempts, locked_until FROM login_attempts WHERE email = ?', ('login@example.com',)).fetchone()
        assert attempt['failed_attempts'] == 5
        assert attempt['locked_until'] is not None

def test_successful_login_clears_old_failed_attempts(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'login-reset.sqlite3'), 'SECRET_KEY': 'test'})
    client = app.test_client()
    client.post('/auth/register', data={'full_name': 'Login Customer', 'email': 'login@example.com', 'password': 'strong-pass-123'})
    client.post('/auth/login', data={'email': 'login@example.com', 'password': 'wrong-password'})
    client.post('/auth/login', data={'email': 'login@example.com', 'password': 'strong-pass-123'})
    with app.app_context():
        assert get_db().execute('SELECT COUNT(*) AS total FROM login_attempts WHERE email = ?', ('login@example.com',)).fetchone()['total'] == 0
