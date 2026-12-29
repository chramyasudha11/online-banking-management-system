from app import create_app
from database.db import get_db

def test_account_statement_escapes_spreadsheet_formulas(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'statement.csv.sqlite3'), 'SECRET_KEY': 'test'})
    client = app.test_client()
    client.post('/auth/register', data={'full_name': 'Statement Owner', 'email': 'statement-owner@example.com', 'password': 'strong-pass-123'}, follow_redirects=True)
    with app.app_context():
        account = get_db().execute('SELECT id FROM accounts WHERE customer_id = 1').fetchone()
        get_db().execute("INSERT INTO transactions (account_id, transaction_type, amount_paise, balance_after_paise, reference, description) VALUES (?, 'deposit', 100, 100, 'csv-safe-reference', '=HYPERLINK(\"https://example.invalid\")')", (account['id'],))
        get_db().commit()
    response = client.get(f"/accounts/{account['id']}/statement.csv")
    assert response.status_code == 200
    assert response.mimetype == 'text/csv'
    assert b"'=HYPERLINK" in response.data
