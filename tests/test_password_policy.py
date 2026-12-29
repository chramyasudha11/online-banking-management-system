from app import create_app

def test_registration_rejects_password_without_number(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'password-policy.sqlite3'), 'SECRET_KEY': 'test'})
    response = app.test_client().post('/auth/register', data={'full_name': 'Policy Customer', 'email': 'policy@example.com', 'password': 'passwordonly'})
    assert response.status_code == 200
    assert b'letter and a number' in response.data

def test_registration_rejects_password_without_letter(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'password-digits.sqlite3'), 'SECRET_KEY': 'test'})
    response = app.test_client().post('/auth/register', data={'full_name': 'Policy Customer', 'email': 'policy@example.com', 'password': '123456789'})
    assert response.status_code == 200
    assert b'letter and a number' in response.data

def test_registration_accepts_password_with_letter_and_number(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'password-valid.sqlite3'), 'SECRET_KEY': 'test'})
    response = app.test_client().post('/auth/register', data={'full_name': 'Policy Customer', 'email': 'policy@example.com', 'password': 'SecurePass123'})
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/dashboard')
