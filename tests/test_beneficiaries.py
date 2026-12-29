from app import create_app
from database.db import get_db

def register(client, name, email):
    client.post('/auth/register', data={'full_name': name, 'email': email, 'password': 'strong-pass-123'}, follow_redirects=True)

def test_customer_can_add_list_and_remove_own_beneficiary(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'beneficiaries.sqlite3'), 'SECRET_KEY': 'test'})
    owner = app.test_client()
    recipient = app.test_client()
    register(owner, 'Owner Customer', 'owner@example.com')
    register(recipient, 'Recipient Customer', 'recipient@example.com')
    with app.app_context():
        db = get_db()
        target = db.execute('SELECT a.account_number FROM accounts a JOIN customers c ON c.id = a.customer_id WHERE c.email = ?', ('recipient@example.com',)).fetchone()
        target_number = target['account_number']
    response = owner.post('/beneficiaries', data={'display_name': 'Rent account', 'account_number': target_number}, follow_redirects=True)
    assert response.status_code == 200
    assert b'Rent account' in response.data
    with app.app_context():
        row = get_db().execute('SELECT id, customer_id FROM beneficiaries WHERE account_number = ?', (target_number,)).fetchone()
        beneficiary_id = row['id']
    response = owner.post(f'/beneficiaries/{beneficiary_id}/delete', follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        assert get_db().execute('SELECT COUNT(*) AS total FROM beneficiaries').fetchone()['total'] == 0

def test_customer_cannot_remove_another_customers_beneficiary(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'beneficiary-owner.sqlite3'), 'SECRET_KEY': 'test'})
    owner = app.test_client()
    other = app.test_client()
    recipient = app.test_client()
    register(owner, 'Owner Customer', 'owner@example.com')
    register(other, 'Other Customer', 'other@example.com')
    register(recipient, 'Recipient Customer', 'recipient@example.com')
    with app.app_context():
        db = get_db()
        target = db.execute('SELECT a.account_number FROM accounts a JOIN customers c ON c.id = a.customer_id WHERE c.email = ?', ('recipient@example.com',)).fetchone()['account_number']
        owner_id = db.execute('SELECT id FROM customers WHERE email = ?', ('owner@example.com',)).fetchone()['id']
        db.execute('INSERT INTO beneficiaries (customer_id, display_name, account_number) VALUES (?, ?, ?)', (owner_id, 'Saved recipient', target))
        db.commit()
        beneficiary_id = db.execute('SELECT id FROM beneficiaries WHERE customer_id = ?', (owner_id,)).fetchone()['id']
    other.post(f'/beneficiaries/{beneficiary_id}/delete', follow_redirects=True)
    with app.app_context():
        assert get_db().execute('SELECT COUNT(*) AS total FROM beneficiaries WHERE id = ?', (beneficiary_id,)).fetchone()['total'] == 1

def test_duplicate_beneficiary_is_not_inserted_twice(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'duplicate.sqlite3'), 'SECRET_KEY': 'test'})
    owner = app.test_client()
    recipient = app.test_client()
    register(owner, 'Owner Customer', 'owner@example.com')
    register(recipient, 'Recipient Customer', 'recipient@example.com')
    with app.app_context():
        number = get_db().execute('SELECT a.account_number FROM accounts a JOIN customers c ON c.id = a.customer_id WHERE c.email = ?', ('recipient@example.com',)).fetchone()['account_number']
    data = {'display_name': 'Saved recipient', 'account_number': number}
    owner.post('/beneficiaries', data=data)
    owner.post('/beneficiaries', data=data)
    with app.app_context():
        assert get_db().execute('SELECT COUNT(*) AS total FROM beneficiaries').fetchone()['total'] == 1