from app import create_app
from database.db import get_db

def register(client, name, email):
    client.post('/auth/register', data={'full_name': name, 'email': email, 'password': 'strong-pass-123'}, follow_redirects=True)

def account_for(app, email):
    with app.app_context():
        return dict(get_db().execute('SELECT a.id, a.account_number FROM accounts a JOIN customers c ON c.id = a.customer_id WHERE c.email = ?', (email,)).fetchone())

def test_successful_transfer_notifies_sender_and_recipient(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'transfer-notifications.sqlite3'), 'SECRET_KEY': 'test'})
    sender = app.test_client()
    receiver = app.test_client()
    register(sender, 'Sender Example', 'sender-notice@example.com')
    register(receiver, 'Receiver Example', 'receiver-notice@example.com')
    source = account_for(app, 'sender-notice@example.com')
    target = account_for(app, 'receiver-notice@example.com')
    with app.app_context():
        get_db().execute('UPDATE accounts SET balance_paise = 50000 WHERE id = ?', (source['id'],))
        get_db().commit()
    response = sender.post('/transfer', data={'source_account': source['id'], 'destination_account': target['account_number'], 'amount': '100.00'}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        notifications = get_db().execute('SELECT c.email, n.title FROM notifications n JOIN customers c ON c.id = n.customer_id ORDER BY n.id').fetchall()
        assert [(row['email'], row['title']) for row in notifications] == [('sender-notice@example.com', 'Transfer sent'), ('receiver-notice@example.com', 'Transfer received')]
