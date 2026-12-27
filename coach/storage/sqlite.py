from __future__ import annotations

# The SQLite version of the Database interface. All the SQL lives here.
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from coach.models import Action, Goal, Status
from coach.storage.database import UnknownGoalError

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
    goal_id          INTEGER NOT NULL REFERENCES goals(id),
    description      TEXT    NOT NULL,
    duration_minutes INTEGER NOT NULL,
    status           TEXT    NOT NULL DEFAULT 'pending'
)
"""

# Each action with the domain of its goal. Add a WHERE to choose which actions.
_SELECT_ACTIONS = """
SELECT actions.*, goals.domain
FROM actions
JOIN goals ON goals.id = actions.goal_id
"""

_SAMPLE_GOALS = [
    ("Chess", "Reach 1200 on Lichess"),
    ("Guitar", "Play three songs from start to finish"),
    ("Piano", "Play a simple piece with both hands"),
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
        connection.execute("PRAGMA foreign_keys = ON")  # off by default in SQLite
        try:
            with connection:  # commits, or rolls back on error
                yield connection
        finally:
            connection.close()

    def init(self) -> None:
        """Create the tables, and add sample goals if there are none."""
        with self.connect() as connection:
            connection.execute(_CREATE_GOALS)
            count = connection.execute("SELECT COUNT(*) FROM goals").fetchone()[0]
            if count == 0:
                connection.executemany(
                    "INSERT INTO goals (domain, description) VALUES (?, ?)",
                    _SAMPLE_GOALS,
                )

            connection.execute(_CREATE_ACTIONS)

    def list_goals(self) -> list[Goal]:
        with self.connect() as connection:
            rows = connection.execute("SELECT * FROM goals ORDER BY id").fetchall()
        return [_to_goal(row) for row in rows]

    def list_today(self) -> list[Action]:
        with self.connect() as connection:
            rows = connection.execute(
                _SELECT_ACTIONS + "WHERE actions.date = ? ORDER BY actions.id",
                (date.today().isoformat(),),
            ).fetchall()
        return [_to_action(row) for row in rows]

    def create_action(
        self, goal_id: int, description: str, duration_minutes: int
    ) -> Action:
        try:
            with self.connect() as connection:
                cursor = connection.execute(
                    "INSERT INTO actions (date, goal_id, description, duration_minutes)"
                    " VALUES (?, ?, ?, ?)",
                    (date.today().isoformat(), goal_id, description, duration_minutes),
                )
                row = connection.execute(
                    _SELECT_ACTIONS + "WHERE actions.id = ?", (cursor.lastrowid,)
                ).fetchone()
        except sqlite3.IntegrityError as error:
            if error.sqlite_errorname != "SQLITE_CONSTRAINT_FOREIGNKEY":
                raise
            raise UnknownGoalError(f"There is no goal with id {goal_id}") from error
        return _to_action(row)

    def set_status(self, action_id: int, status: Status) -> Action | None:
        with self.connect() as connection:
            connection.execute(
                "UPDATE actions SET status = ? WHERE id = ?",
                (status.value, action_id),
            )
            row = connection.execute(
                _SELECT_ACTIONS + "WHERE actions.id = ?", (action_id,)
            ).fetchone()
        return _to_action(row) if row else None


def _to_goal(row: sqlite3.Row) -> Goal:
    return Goal(id=row["id"], domain=row["domain"], description=row["description"])


def _to_action(row: sqlite3.Row) -> Action:
    return Action(
        id=row["id"],
        domain=row["domain"],
        description=row["description"],
        duration_minutes=row["duration_minutes"],
        status=Status(row["status"]),
    )
