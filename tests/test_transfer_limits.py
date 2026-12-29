from app import create_app
from database.db import get_db

def register(client, name, email):
    client.post('/auth/register', data={'full_name': name, 'email': email, 'password': 'strong-pass-123'}, follow_redirects=True)

def get_account(app, email):
    with app.app_context():
        row = get_db().execute('SELECT a.id, a.account_number FROM accounts a JOIN customers c ON c.id = a.customer_id WHERE c.email = ?', (email,)).fetchone()
        return dict(row)

def test_customer_daily_transfer_limit_applies_across_requests(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'daily-limit.sqlite3'), 'SECRET_KEY': 'test'})
    sender = app.test_client()
    receiver = app.test_client()
    register(sender, 'Sender Customer', 'sender@example.com')
    register(receiver, 'Receiver Customer', 'receiver@example.com')
    source = get_account(app, 'sender@example.com')
    target = get_account(app, 'receiver@example.com')
    with app.app_context():
        get_db().execute('UPDATE accounts SET balance_paise = 20000000 WHERE id = ?', (source['id'],))
        get_db().commit()
    first = sender.post('/transfer', data={'source_account': str(source['id']), 'destination_account': target['account_number'], 'amount': '60000.00'}, follow_redirects=True)
    second = sender.post('/transfer', data={'source_account': str(source['id']), 'destination_account': target['account_number'], 'amount': '50000.00'}, follow_redirects=True)
    assert first.status_code == 200 and b'transfer completed successfully' in first.data
    assert second.status_code == 200 and b'daily demo transfer limit' in second.data
    with app.app_context():
        total = get_db().execute("SELECT COALESCE(SUM(amount_paise), 0) AS total FROM transactions WHERE transaction_type = 'transfer_out'").fetchone()['total']
        assert total == 6000000
