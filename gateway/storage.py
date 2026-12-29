"""SQLite conversation persistence for the SOCRATE gateway."""
import sqlite3
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


class SessionStore:
    def __init__(self, path: str | Path = "gateway/socrate.sqlite3"):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def init_db(self):
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                provider TEXT NOT NULL DEFAULT 'slm',
                hint_level INTEGER NOT NULL DEFAULT 1,
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                tests_passing INTEGER NOT NULL DEFAULT 0
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                model TEXT,
                latency_ms REAL,
                FOREIGN KEY(session_id) REFERENCES sessions(id)
            )""")

    def create_session(self) -> str:
        session_id = str(uuid4())
        with self.connect() as db:
            db.execute("INSERT INTO sessions(id, created_at) VALUES (?, ?)", (session_id, timestamp()))
        return session_id

    def get_session(self, session_id: str):
        with self.connect() as db:
            row = db.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
            return dict(row) if row else None

    def update_state(self, session_id: str, *, hint_level: int, failed_attempts: int,
                     tests_passing: bool, provider: str):
        with self.connect() as db:
            db.execute("""UPDATE sessions
                SET hint_level=?, failed_attempts=?, tests_passing=?, provider=?
                WHERE id=?""", (hint_level, failed_attempts, int(tests_passing), provider, session_id))

    def add_message(self, session_id: str, role: str, content: str,
                    model: str | None = None, latency_ms: float | None = None):
        with self.connect() as db:
            db.execute("""INSERT INTO messages(session_id, role, content, created_at, model, latency_ms)
                VALUES (?, ?, ?, ?, ?, ?)""",
                (session_id, role, content, timestamp(), model, latency_ms))

    def get_messages(self, session_id: str) -> list[dict]:
        with self.connect() as db:
            rows = db.execute("""SELECT role, content, model, latency_ms, created_at
                FROM messages WHERE session_id=? ORDER BY id""", (session_id,)).fetchall()
            return [dict(row) for row in rows]
