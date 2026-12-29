from app import create_app
from database.db import get_db

def test_loan_application_rejects_infinite_amount(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'loan-infinite.sqlite3'), 'SECRET_KEY': 'test'})
    client = app.test_client()
    client.post('/auth/register', data={'full_name': 'Loan Customer', 'email': 'loan-infinite@example.com', 'password': 'strong-pass-123'}, follow_redirects=True)
    response = client.post('/loans', data={'loan_type': 'personal', 'amount': 'Infinity', 'purpose': 'Testing invalid amount input'}, follow_redirects=True)
    assert response.status_code == 200
    assert b'Loan amount must be between' in response.data
    with app.app_context():
        assert get_db().execute('SELECT COUNT(*) FROM loan_applications').fetchone()[0] == 0
