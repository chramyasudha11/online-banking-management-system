from app import create_app
from database.db import get_db

def register(client, name, email):
    client.post('/auth/register', data={'full_name': name, 'email': email, 'password': 'strong-pass-123'}, follow_redirects=True)

def customer_id(app, email):
    with app.app_context():
        return get_db().execute('SELECT id FROM customers WHERE email = ?', (email,)).fetchone()['id']

def test_notification_actions_cannot_change_another_customers_rows(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'notifications.sqlite3'), 'SECRET_KEY': 'test'})
    first = app.test_client()
    second = app.test_client()
    register(first, 'Notification One', 'notice1@example.com')
    register(second, 'Notification Two', 'notice2@example.com')
    second_id = customer_id(app, 'notice2@example.com')
    with app.app_context():
        cursor = get_db().execute('INSERT INTO notifications (customer_id, title, message, is_read) VALUES (?, ?, ?, 1)', (second_id, 'Private update', 'Only the second customer can manage this.'))
        notification_id = cursor.lastrowid
        get_db().commit()
    first.post(f'/notifications/{notification_id}/read')
    first.post(f'/notifications/{notification_id}/delete')
    with app.app_context():
        row = get_db().execute('SELECT is_read FROM notifications WHERE id = ?', (notification_id,)).fetchone()
        assert row is not None
        assert row['is_read'] == 1
