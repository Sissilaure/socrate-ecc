"""Persistance SQLite de State et des informations de routage."""

import sqlite3
from contextlib import closing
from pathlib import Path

from contracts.types import State
from gateway.router.escalation import RoutingState


class SessionStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS gateway_sessions (
                id TEXT PRIMARY KEY,
                state_json TEXT NOT NULL,
                provider TEXT NOT NULL,
                failures INTEGER NOT NULL,
                revision INTEGER NOT NULL
            )""")

    def load(self, session_id: str) -> tuple[State, RoutingState, int] | None:
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute(
                "SELECT state_json, provider, failures, revision FROM gateway_sessions WHERE id=?",
                (session_id,),
            ).fetchone()
        if row is None:
            return None
        return State.model_validate_json(row[0]), RoutingState(row[1], row[2]), row[3]

    def save(self, state: State, routing: RoutingState, revision: int) -> bool:
        """Une seule transaction ; évite d'écraser un tour concurrent."""
        values = (state.model_dump_json(), routing.provider,
                  routing.failed_attempts_after_final_hint)
        with closing(sqlite3.connect(self.path)) as db, db:
            if revision == 0:
                cursor = db.execute(
                    "INSERT OR IGNORE INTO gateway_sessions VALUES (?, ?, ?, ?, 1)",
                    (state.session_id, *values),
                )
            else:
                cursor = db.execute(
                    "UPDATE gateway_sessions SET state_json=?, provider=?, failures=?, "
                    "revision=revision+1 WHERE id=? AND revision=?",
                    (*values, state.session_id, revision),
                )
            return cursor.rowcount == 1
