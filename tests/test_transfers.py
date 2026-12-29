from app import create_app
from database.db import get_db

def register(client, name, email):
    client.post('/auth/register', data={'full_name': name, 'email': email, 'password': 'strong-pass-123'}, follow_redirects=True)

def account(app, email):
    with app.app_context():
        row = get_db().execute('SELECT a.id, a.account_number FROM accounts a JOIN customers c ON c.id = a.customer_id WHERE c.email = ?', (email,)).fetchone()
        return dict(row)

def test_transfer_updates_both_accounts_and_writes_matching_ledger(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'transfer.sqlite3'), 'SECRET_KEY': 'test'})
    sender = app.test_client()
    receiver = app.test_client()
    register(sender, 'Sender Customer', 'sender@example.com')
    register(receiver, 'Receiver Customer', 'receiver@example.com')
    source = account(app, 'sender@example.com')
    target = account(app, 'receiver@example.com')
    with app.app_context():
        get_db().execute('UPDATE accounts SET balance_paise = 50000 WHERE id = ?', (source['id'],))
        get_db().commit()
    response = sender.post('/transfer', data={'source_account': str(source['id']), 'destination_account': target['account_number'], 'amount': '125.25'}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        db = get_db()
        balances = db.execute('SELECT id, balance_paise FROM accounts WHERE id IN (?, ?)', (source['id'], target['id'])).fetchall()
        rows = db.execute('SELECT transaction_type, amount_paise, reference, transfer_reference FROM transactions WHERE account_id IN (?, ?) ORDER BY id', (source['id'], target['id'])).fetchall()
        assert {row['id']: row['balance_paise'] for row in balances} == {source['id']: 37475, target['id']: 12525}
        assert [row['transaction_type'] for row in rows] == ['transfer_out', 'transfer_in']
        assert rows[0]['amount_paise'] == rows[1]['amount_paise'] == 12525
        assert rows[0]['reference'] != rows[1]['reference']
        assert rows[0]['transfer_reference'] == rows[1]['transfer_reference']

def test_transfer_rejects_insufficient_balance_without_ledger_entries(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'insufficient.sqlite3'), 'SECRET_KEY': 'test'})
    sender = app.test_client()
    receiver = app.test_client()
    register(sender, 'Sender Customer', 'sender@example.com')
    register(receiver, 'Receiver Customer', 'receiver@example.com')
    source = account(app, 'sender@example.com')
    target = account(app, 'receiver@example.com')
    response = sender.post('/transfer', data={'source_account': str(source['id']), 'destination_account': target['account_number'], 'amount': '10.00'}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        db = get_db()
        assert db.execute('SELECT COUNT(*) AS total FROM transactions').fetchone()['total'] == 0
        assert db.execute('SELECT balance_paise FROM accounts WHERE id = ?', (target['id'],)).fetchone()['balance_paise'] == 0

def test_transfer_rejects_same_account(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'self.sqlite3'), 'SECRET_KEY': 'test'})
    client = app.test_client()
    register(client, 'Sender Customer', 'sender@example.com')
    source = account(app, 'sender@example.com')
    response = client.post('/transfer', data={'source_account': str(source['id']), 'destination_account': source['account_number'], 'amount': '10.00'}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        assert get_db().execute('SELECT COUNT(*) AS total FROM transactions').fetchone()['total'] == 0