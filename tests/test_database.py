import sqlite3

from app import create_app


def test_database_initializes_tables(tmp_path):
    database = tmp_path / "test-banking.sqlite3"
    app = create_app({"TESTING": True, "DATABASE": str(database), "SECRET_KEY": "test-secret"})

    with app.app_context():
        connection = sqlite3.connect(database)
        names = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        connection.close()

    assert {"customers", "accounts", "transactions"}.issubset(names)
