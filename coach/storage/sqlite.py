from __future__ import annotations

# The SQLite version of the Database interface. All the SQL lives here.
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from coach.models import Action, Status

_CREATE_GOALS = """
CREATE TABLE IF NOT EXISTS goals (
    id          INTEGER PRIMARY KEY,
    domain      TEXT    NOT NULL UNIQUE,
    description TEXT    NOT NULL
)
"""

_CREATE_ACTIONS = """
CREATE TABLE IF NOT EXISTS actions (
    id               INTEGER PRIMARY KEY,
    date             TEXT    NOT NULL,
    domain           TEXT    NOT NULL,
    description      TEXT    NOT NULL,
    duration_minutes INTEGER NOT NULL,
    status           TEXT    NOT NULL DEFAULT 'pending'
)
"""

_SAMPLE_GOALS = [
    ("Chess", "Reach 1200 on Lichess"),
    ("Guitar", "Play three songs from start to finish"),
    ("Piano", "Play a simple piece with both hands"),
]

_SAMPLE_ACTIONS = [
    ("Chess", "Play one slow game", 30),
    ("Guitar", "Practise chord changes", 20),
    ("Piano", "Learn the first 8 bars", 30),
]


class SqliteDatabase:
    def __init__(self, path: Path) -> None:
        self._path = path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Open the database, save the changes if all went well, then close it."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self._path)
        connection.row_factory = sqlite3.Row  # lets us write row["domain"]
        try:
            with connection:  # commits, or rolls back on error
                yield connection
        finally:
            connection.close()

    def init(self) -> None:
        """Create the tables, and add sample rows to those that are empty."""
        with self.connect() as connection:
            connection.execute(_CREATE_GOALS)
            count = connection.execute("SELECT COUNT(*) FROM goals").fetchone()[0]
            if count == 0:
                connection.executemany(
                    "INSERT INTO goals (domain, description) VALUES (?, ?)",
                    _SAMPLE_GOALS,
                )

            connection.execute(_CREATE_ACTIONS)
            count = connection.execute("SELECT COUNT(*) FROM actions").fetchone()[0]
            if count == 0:
                today = date.today().isoformat()
                connection.executemany(
                    "INSERT INTO actions (date, domain, description, duration_minutes) "
                    "VALUES (?, ?, ?, ?)",
                    [(today, *sample) for sample in _SAMPLE_ACTIONS],
                )

    def list_today(self) -> list[Action]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM actions WHERE date = ? ORDER BY id",
                (date.today().isoformat(),),
            ).fetchall()
        return [_to_action(row) for row in rows]

    def set_status(self, action_id: int, status: Status) -> Action | None:
        with self.connect() as connection:
            connection.execute(
                "UPDATE actions SET status = ? WHERE id = ?",
                (status.value, action_id),
            )
            row = connection.execute(
                "SELECT * FROM actions WHERE id = ?", (action_id,)
            ).fetchone()
        return _to_action(row) if row else None


def _to_action(row: sqlite3.Row) -> Action:
    return Action(
        id=row["id"],
        domain=row["domain"],
        description=row["description"],
        duration_minutes=row["duration_minutes"],
        status=Status(row["status"]),
    )
