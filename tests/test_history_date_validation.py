from app import create_app

def test_transaction_history_rejects_invalid_and_reversed_dates(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'history-dates.sqlite3'), 'SECRET_KEY': 'test'})
    client = app.test_client()
    client.post('/auth/register', data={'full_name': 'Date Filter', 'email': 'date-filter@example.com', 'password': 'strong-pass-123'}, follow_redirects=True)
    invalid = client.get('/transactions?from=not-a-date')
    assert invalid.status_code == 400
    reversed_range = client.get('/transactions?from=2026-12-20&to=2026-12-01')
    assert reversed_range.status_code == 400
    valid = client.get('/transactions?from=2026-12-01&to=2026-12-20')
    assert valid.status_code == 200
