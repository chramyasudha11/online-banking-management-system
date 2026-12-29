import os
import sqlite3
from flask import current_app, g


def get_db():
    if "db" not in g:
        database = current_app.config["DATABASE"]
        os.makedirs(os.path.dirname(database) or ".", exist_ok=True)
        g.db = sqlite3.connect(database, timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
        g.db.execute("PRAGMA busy_timeout = 10000")
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as schema_file:
        db.executescript(schema_file.read())
    account_columns = {row['name'] for row in db.execute('PRAGMA table_info(accounts)').fetchall()}
    if 'nickname' not in account_columns:
        db.execute('ALTER TABLE accounts ADD COLUMN nickname TEXT')
    columns = {row['name'] for row in db.execute('PRAGMA table_info(transactions)').fetchall()}
    if 'transfer_reference' not in columns:
        db.execute('ALTER TABLE transactions ADD COLUMN transfer_reference TEXT')
    db.commit()


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()
