from app import create_app
from database.db import get_db

def make_app(tmp_path):
    return create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'money.sqlite3'), 'SECRET_KEY': 'test-secret'})

def register(client, name, email):
    return client.post('/auth/register', data={
        'full_name': name, 'email': email, 'phone': '9999999999',
        'password': 'strong-pass-123',
    }, follow_redirects=True)

def account_for(app, email):
    with app.app_context():
        return dict(get_db().execute('SELECT accounts.id, accounts.account_number, accounts.balance_paise FROM accounts JOIN customers ON customers.id = accounts.customer_id WHERE customers.email = ?', (email,)).fetchone())

def test_deposit_and_withdrawal_update_balance_and_ledger(tmp_path):
    app = make_app(tmp_path)
    client = app.test_client()
    register(client, 'Asha Customer', 'asha@example.com')
    account = account_for(app, 'asha@example.com')
    response = client.post(f"/accounts/{account['id']}/deposit", data={'amount': '250.00'}, follow_redirects=True)
    assert response.status_code == 200
    response = client.post(f"/accounts/{account['id']}/withdraw", data={'amount': '75.50'}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        db = get_db()
        saved = db.execute('SELECT balance_paise FROM accounts WHERE id = ?', (account['id'],)).fetchone()
        ledger = db.execute('SELECT transaction_type, amount_paise, balance_after_paise FROM transactions WHERE account_id = ? ORDER BY id', (account['id'],)).fetchall()
        assert saved['balance_paise'] == 17450
        assert [(row['transaction_type'], row['amount_paise'], row['balance_after_paise']) for row in ledger] == [('deposit', 25000, 25000), ('withdrawal', 7550, 17450)]

def test_withdrawal_cannot_make_balance_negative(tmp_path):
    app = make_app(tmp_path)
    client = app.test_client()
    register(client, 'Asha Customer', 'asha@example.com')
    account = account_for(app, 'asha@example.com')
    client.post(f"/accounts/{account['id']}/withdraw", data={'amount': '1.00'})
    with app.app_context():
        db = get_db()
        saved = db.execute('SELECT balance_paise FROM accounts WHERE id = ?', (account['id'],)).fetchone()
        count = db.execute('SELECT COUNT(*) AS total FROM transactions').fetchone()['total']
        assert saved['balance_paise'] == 0
        assert count == 0

def test_customer_cannot_deposit_into_another_customers_account(tmp_path):
    app = make_app(tmp_path)
    first = app.test_client()
    second = app.test_client()
    register(first, 'Asha Customer', 'asha@example.com')
    register(second, 'Bala Customer', 'bala@example.com')
    other_account = account_for(app, 'bala@example.com')
    response = first.post(f"/accounts/{other_account['id']}/deposit", data={'amount': '100.00'}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        db = get_db()
        saved = db.execute('SELECT balance_paise FROM accounts WHERE id = ?', (other_account['id'],)).fetchone()
        assert saved['balance_paise'] == 0