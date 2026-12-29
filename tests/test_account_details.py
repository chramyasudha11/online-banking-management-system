from app import create_app

def test_customer_can_view_own_account_details(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'account-details.sqlite3'), 'SECRET_KEY': 'test'})
    client = app.test_client()
    client.post('/auth/register', data={'full_name': 'Account Owner', 'email': 'owner@example.com', 'password': 'strong-pass-123'})
    with app.app_context():
        from database.db import get_db
        account_id = get_db().execute('SELECT id FROM accounts').fetchone()['id']
    response = client.get(f'/accounts/{account_id}')
    assert response.status_code == 200
    assert b'Available demo balance' in response.data

def test_customer_cannot_view_another_customers_account_details(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'account-private.sqlite3'), 'SECRET_KEY': 'test'})
    first = app.test_client()
    second = app.test_client()
    first.post('/auth/register', data={'full_name': 'First Owner', 'email': 'first@example.com', 'password': 'strong-pass-123'})
    second.post('/auth/register', data={'full_name': 'Second Owner', 'email': 'second@example.com', 'password': 'strong-pass-123'})
    with app.app_context():
        from database.db import get_db
        account_id = get_db().execute("SELECT a.id FROM accounts a JOIN customers c ON c.id = a.customer_id WHERE c.email = 'first@example.com'").fetchone()['id']
    assert second.get(f'/accounts/{account_id}').status_code == 404
