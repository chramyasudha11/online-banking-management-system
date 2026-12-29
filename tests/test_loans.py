from app import create_app
from database.db import get_db

def register(client, name, email):
    client.post('/auth/register', data={'full_name': name, 'email': email, 'password': 'strong-pass-123'}, follow_redirects=True)

def test_customer_can_submit_and_view_loan_application(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'loans.sqlite3'), 'SECRET_KEY': 'test'})
    client = app.test_client()
    register(client, 'Loan Customer', 'loan@example.com')
    response = client.post('/loans', data={'loan_type': 'education', 'amount': '125000.50', 'purpose': 'Tuition fees for final year engineering'}, follow_redirects=True)
    assert response.status_code == 200
    assert b'Education' in response.data
    assert b'125000.50' in response.data
    with app.app_context():
        loan = get_db().execute('SELECT loan_type, amount_paise, status FROM loan_applications').fetchone()
        assert (loan['loan_type'], loan['amount_paise'], loan['status']) == ('education', 12500050, 'pending')

def test_loan_form_rejects_invalid_type_amount_and_short_purpose(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'invalid-loans.sqlite3'), 'SECRET_KEY': 'test'})
    client = app.test_client()
    register(client, 'Loan Customer', 'loan@example.com')
    cases = [
        {'loan_type': 'gold', 'amount': '5000', 'purpose': 'A valid purpose description'},
        {'loan_type': 'personal', 'amount': '10', 'purpose': 'A valid purpose description'},
        {'loan_type': 'personal', 'amount': '5000', 'purpose': 'short'},
    ]
    for data in cases:
        response = client.post('/loans', data=data, follow_redirects=True)
        assert response.status_code == 200
    with app.app_context():
        assert get_db().execute('SELECT COUNT(*) AS total FROM loan_applications').fetchone()['total'] == 0

def test_customer_only_sees_own_loan_applications(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'loan-privacy.sqlite3'), 'SECRET_KEY': 'test'})
    first = app.test_client()
    second = app.test_client()
    register(first, 'First Customer', 'first@example.com')
    register(second, 'Second Customer', 'second@example.com')
    first.post('/loans', data={'loan_type': 'home', 'amount': '250000', 'purpose': 'Purchase a small residential property'})
    response = second.get('/loans')
    assert b'No loan applications submitted.' in response.data
    assert b'250000.00' not in response.data