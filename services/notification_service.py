from database.db import get_db

def create_notification(customer_id, title, message):
    db = get_db()
    db.execute('INSERT INTO notifications (customer_id, title, message) VALUES (?, ?, ?)', (customer_id, title[:100], message[:500]))
