from app import create_app

def test_create_admin_cli_adds_admin_user(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'admin.sqlite3'), 'SECRET_KEY': 'test'})
    runner = app.test_cli_runner()
    result = runner.invoke(args=['create-admin'], input='admin@example.com\nBank Admin\nStrongAdminPass123!\nStrongAdminPass123!\n')
    assert result.exit_code == 0
    with app.app_context():
        from database.db import get_db
        admin = get_db().execute('SELECT email, role FROM customers WHERE email = ?', ('admin@example.com',)).fetchone()
        assert admin['role'] == 'admin'