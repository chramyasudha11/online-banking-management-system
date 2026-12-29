from app import create_app

def test_health_endpoint_returns_service_status(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'health.sqlite3'), 'SECRET_KEY': 'test'})
    response = app.test_client().get('/health')
    assert response.status_code == 200
    assert response.is_json
    assert response.get_json() == {'status': 'ok', 'service': 'online-banking-management-system'}

def test_home_page_renders_public_landing_page(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'home.sqlite3'), 'SECRET_KEY': 'test'})
    response = app.test_client().get('/')
    assert response.status_code == 200
    assert b'Northstar Bank' in response.data
