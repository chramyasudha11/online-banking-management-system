from app import create_app
from database.db import get_db

def test_profile_update_validates_and_saves_contact_details(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'profile.sqlite3'), 'SECRET_KEY': 'test'})
    client = app.test_client()
    client.post('/auth/register', data={'full_name': 'Profile Customer', 'email': 'profile@example.com', 'password': 'strong-pass-123'})
    invalid = client.post('/profile', data={'full_name': 'Profile Customer', 'phone': '12AB'}, follow_redirects=True)
    assert invalid.status_code == 200
    assert b'7 to 15 digits' in invalid.data
    with app.app_context():
        phone = get_db().execute('SELECT phone FROM customers WHERE email = ?', ('profile@example.com',)).fetchone()['phone']
        assert phone is None
    valid = client.post('/profile', data={'full_name': 'Updated Customer', 'phone': '9876543210'}, follow_redirects=True)
    assert valid.status_code == 200
    assert b'Updated Customer' in valid.data
    with app.app_context():
        row = get_db().execute('SELECT full_name, phone FROM customers WHERE email = ?', ('profile@example.com',)).fetchone()
        assert row['full_name'] == 'Updated Customer'
        assert row['phone'] == '9876543210'
