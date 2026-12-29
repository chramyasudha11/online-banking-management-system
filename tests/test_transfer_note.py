from app import create_app
from database.db import get_db

def test_transfer_note_is_saved_in_both_ledger_entries(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'transfer-note.sqlite3'), 'SECRET_KEY': 'test'})
    sender = app.test_client()
    receiver = app.test_client()
    sender.post('/auth/register', data={'full_name': 'Note Sender', 'email': 'note-sender@example.com', 'password': 'strong-pass-123'}, follow_redirects=True)
    receiver.post('/auth/register', data={'full_name': 'Note Receiver', 'email': 'note-receiver@example.com', 'password': 'strong-pass-123'}, follow_redirects=True)
    with app.app_context():
        accounts = get_db().execute('SELECT id, customer_id, account_number FROM accounts ORDER BY id').fetchall()
        get_db().execute('UPDATE accounts SET balance_paise = 50000 WHERE id = ?', (accounts[0]['id'],))
        get_db().commit()
        source_id, target_number = accounts[0]['id'], accounts[1]['account_number']
    response = sender.post('/transfer', data={'source_account': source_id, 'destination_account': target_number, 'amount': '100.00', 'note': 'Shared expenses'}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        rows = get_db().execute('SELECT description FROM transactions ORDER BY id').fetchall()
        assert rows[0]['description'] == f'Transfer to {target_number} · Shared expenses'
        assert rows[1]['description'] == 'Incoming demo transfer · Shared expenses'
