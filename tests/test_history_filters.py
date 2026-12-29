from app import create_app
from database.db import get_db

def register(client, name, email):
    client.post('/auth/register', data={'full_name': name, 'email': email, 'password': 'strong-pass-123'}, follow_redirects=True)

def account_id(app, email):
    with app.app_context():
        return get_db().execute('SELECT a.id FROM accounts a JOIN customers c ON c.id = a.customer_id WHERE c.email = ?', (email,)).fetchone()['id']

def test_transaction_history_filters_are_customer_scoped(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'history.sqlite3'), 'SECRET_KEY': 'test'})
    first = app.test_client()
    second = app.test_client()
    register(first, 'History One', 'history1@example.com')
    register(second, 'History Two', 'history2@example.com')
    first_account = account_id(app, 'history1@example.com')
    second_account = account_id(app, 'history2@example.com')
    first.post(f'/accounts/{first_account}/deposit', data={'amount': '125.00'})
    second.post(f'/accounts/{second_account}/deposit', data={'amount': '250.00'})
    response = first.get('/transactions?type=deposit')
    assert response.status_code == 200
    assert b'125.00' in response.data
    assert b'250.00' not in response.data
    response = first.get('/transactions?account=999999')
    assert response.status_code == 200
    assert b'No transactions match these filters.' in response.data
