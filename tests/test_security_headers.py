from app import create_app

def test_application_responses_include_security_headers(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'headers.sqlite3'), 'SECRET_KEY': 'test'})
    response = app.test_client().get('/health')
    assert response.status_code == 200
    assert response.headers['X-Content-Type-Options'] == 'nosniff'
    assert response.headers['X-Frame-Options'] == 'DENY'
    assert response.headers['Referrer-Policy'] == 'strict-origin-when-cross-origin'
    assert response.headers['Permissions-Policy'] == 'camera=(), microphone=(), geolocation=()'
