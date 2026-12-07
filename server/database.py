import sqlite3
from contextlib import closing

from config import DB_PATH

SCHEMA = """
    CREATE TABLE IF NOT EXISTS users (
        id            INTEGER   PRIMARY KEY,
        username      TEXT      NOT NULL    UNIQUE,
        password_hash TEXT      NOT NULL
    );

    CREATE TABLE IF NOT EXISTS messages (
        id          INTEGER    PRIMARY KEY,
        username    TEXT       NOT NULL    REFERENCES users(username),
        content     TEXT       NOT NULL,
        sent_at     TEXT       NOT NULL    DEFAULT CURRENT_TIMESTAMP
    );
"""


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with closing(get_connection()) as conn, conn:
        conn.executescript(SCHEMA)


def create_user(username, password_hash):
    try:
        with closing(get_connection()) as conn, conn:
            conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, password_hash),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def get_password_hash(username):
    with closing(get_connection()) as conn, conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE username = ?", (username,)
        ).fetchone()

        if row is None:
            return None

        return row["password_hash"]


def save_message(username, content):
    with closing(get_connection()) as conn, conn:
        cursor = conn.execute(
            "INSERT INTO messages (username, content) VALUES (?, ?)",
            (username, content),
        )

        message_id = cursor.lastrowid

        row = conn.execute(
            "SELECT * FROM messages WHERE id = ?", (message_id,)
        ).fetchone()

        return dict(row)
