from app import create_app

def test_customer_can_register_login_and_logout(tmp_path):
    database = tmp_path / 'auth.sqlite3'
    app = create_app({'TESTING': True, 'DATABASE': str(database), 'SECRET_KEY': 'test-secret'})
    client = app.test_client()
    response = client.post('/auth/register', data={
        'full_name': 'Sample Customer',
        'email': 'sample@example.com',
        'phone': '9999999999',
        'password': 'strong-pass-123',
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Sample Customer' in response.data
    response = client.post('/auth/logout', follow_redirects=True)
    assert response.status_code == 200
    response = client.post('/auth/login', data={
        'email': 'sample@example.com',
        'password': 'strong-pass-123',
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Sample Customer' in response.data

def test_dashboard_requires_login(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'private.sqlite3'), 'SECRET_KEY': 'test-secret'})
    response = app.test_client().get('/dashboard')
    assert response.status_code == 302
    assert '/auth/login' in response.headers['Location']

def test_registration_rejects_short_password(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'weak.sqlite3'), 'SECRET_KEY': 'test-secret'})
    response = app.test_client().post('/auth/register', data={
        'full_name': 'Sample Customer', 'email': 'sample@example.com', 'password': '123'
    })
    assert response.status_code == 200
    assert b'at least 8 characters' in response.data