import sqlite3
from contextlib import contextmanager
from pathlib import Path

from config import DATABASE_URL

USE_POSTGRES = DATABASE_URL.startswith("postgres")
SQLITE_FILE = Path(__file__).with_name("civicpulse.db")


@contextmanager
def cursor():
    if USE_POSTGRES:
        import psycopg2
        conn = psycopg2.connect(DATABASE_URL)
    else:
        conn = sqlite3.connect(SQLITE_FILE)
    try:
        yield conn.cursor()
        conn.commit()
    finally:
        conn.close()


def query(sql, params=()):
    """Run SQL and return the rows as a list of dictionaries."""
    if USE_POSTGRES:
        sql = sql.replace("?", "%s")
    with cursor() as cur:
        cur.execute(sql, params)
        if cur.description is None:
            return []
        names = [column[0] for column in cur.description]
        return [dict(zip(names, row)) for row in cur.fetchall()]


def init_db():
    id_type = "SERIAL PRIMARY KEY" if USE_POSTGRES else "INTEGER PRIMARY KEY AUTOINCREMENT"
    query(f"""
        CREATE TABLE IF NOT EXISTS reports (
            id {id_type},
            text TEXT NOT NULL,
            area TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            category TEXT NOT NULL,
            urgency TEXT NOT NULL,
            duplicate_of INTEGER,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    query(f"""
        CREATE TABLE IF NOT EXISTS status_log (
            id {id_type},
            issue_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            changed_at TEXT NOT NULL
        )
    """)
