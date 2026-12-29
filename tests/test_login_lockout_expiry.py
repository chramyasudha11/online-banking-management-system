from datetime import datetime, timedelta, timezone
from app import create_app
from database.db import get_db

def test_expired_login_lockout_starts_a_fresh_attempt_window(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'expired-lockout.sqlite3'), 'SECRET_KEY': 'test'})
    client = app.test_client()
    client.post('/auth/register', data={'full_name': 'Login Customer', 'email': 'login@example.com', 'password': 'strong-pass-123'})
    expired = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(timespec='seconds')
    with app.app_context():
        db = get_db()
        db.execute('INSERT INTO login_attempts (email, failed_attempts, locked_until) VALUES (?, ?, ?)', ('login@example.com', 5, expired))
        db.commit()
    response = client.post('/auth/login', data={'email': 'login@example.com', 'password': 'wrong-password'})
    assert response.status_code == 200
    with app.app_context():
        attempt = get_db().execute('SELECT failed_attempts, locked_until FROM login_attempts WHERE email = ?', ('login@example.com',)).fetchone()
        assert attempt['failed_attempts'] == 1
        assert attempt['locked_until'] is None
