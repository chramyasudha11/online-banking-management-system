from flask import Blueprint, redirect, session, url_for
from database.db import get_db
from routes.customer import login_required
from flask import render_template

notifications_bp = Blueprint('notifications', __name__)

@notifications_bp.get('/notifications')
@login_required
def notification_center():
    rows = get_db().execute('SELECT id, title, message, is_read, created_at FROM notifications WHERE customer_id = ? ORDER BY id DESC LIMIT 100', (session['customer_id'],)).fetchall()
    unread = get_db().execute('SELECT COUNT(*) AS total FROM notifications WHERE customer_id = ? AND is_read = 0', (session['customer_id'],)).fetchone()['total']
    return render_template('notifications.html', notifications=rows, unread=unread)

@notifications_bp.post('/notifications/<int:notification_id>/read')
@login_required
def mark_notification_read(notification_id):
    db = get_db()
    db.execute('UPDATE notifications SET is_read = 1 WHERE id = ? AND customer_id = ?', (notification_id, session['customer_id']))
    db.commit()
    return redirect(url_for('notifications.notification_center'))


@notifications_bp.post('/notifications/read-all')
@login_required
def mark_all_notifications_read():
    db = get_db()
    db.execute('UPDATE notifications SET is_read = 1 WHERE customer_id = ? AND is_read = 0', (session['customer_id'],))
    db.commit()
    return redirect(url_for('notifications.notification_center'))


@notifications_bp.post('/notifications/<int:notification_id>/delete')
@login_required
def delete_read_notification(notification_id):
    db = get_db()
    db.execute('DELETE FROM notifications WHERE id = ? AND customer_id = ? AND is_read = 1', (notification_id, session['customer_id']))
    db.commit()
    return redirect(url_for('notifications.notification_center'))
