from __future__ import annotations

# The SQLite version of the Database interface. All the SQL lives here.
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from coach.models import Goal, Task
from coach.storage.database import UnknownGoalError

_CREATE_GOALS = """
CREATE TABLE IF NOT EXISTS goals (
    id          INTEGER PRIMARY KEY,
    domain      TEXT    NOT NULL UNIQUE,
    description TEXT    NOT NULL
)
"""

_CREATE_TASKS = """
CREATE TABLE IF NOT EXISTS tasks (
    id               INTEGER PRIMARY KEY,
    goal_id          INTEGER NOT NULL REFERENCES goals(id),
    description      TEXT    NOT NULL,
    duration_minutes INTEGER NOT NULL,
    created_at       TEXT    NOT NULL,
    planned_for      TEXT,
    completed_at     TEXT
)
"""

# Before 2026-12-28, tasks were "actions" that belonged to one day. We only know
# the day, so a finished action is completed on that day at midnight.
_COPY_ACTIONS_TO_TASKS = """
INSERT INTO tasks
    (id, goal_id, description, duration_minutes, created_at, planned_for, completed_at)
SELECT
    id, goal_id, description, duration_minutes, date || 'T00:00:00', date,
    CASE WHEN status = 'done' THEN date || 'T00:00:00' END
FROM actions
"""

# Each task with the domain of its goal. Add a WHERE to choose which tasks.
_SELECT_TASKS = """
SELECT tasks.*, goals.domain
FROM tasks
JOIN goals ON goals.id = tasks.goal_id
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

            connection.execute(_CREATE_TASKS)
            if _table_exists(connection, "actions"):
                connection.execute(_COPY_ACTIONS_TO_TASKS)
                connection.execute("DROP TABLE actions")

    def list_goals(self) -> list[Goal]:
        with self.connect() as connection:
            rows = connection.execute("SELECT * FROM goals ORDER BY id").fetchall()
        return [_to_goal(row) for row in rows]

    def list_today(self, today: date) -> list[Task]:
        with self.connect() as connection:
            rows = connection.execute(
                _SELECT_TASKS
                + """
                WHERE (tasks.completed_at IS NULL AND tasks.planned_for <= :today)
                   OR date(tasks.completed_at) = :today
                ORDER BY tasks.planned_for, tasks.id
                """,
                {"today": today.isoformat()},
            ).fetchall()
        return [_to_task(row) for row in rows]

    def create_task(
        self,
        goal_id: int,
        description: str,
        duration_minutes: int,
        planned_for: date | None,
    ) -> Task:
        try:
            with self.connect() as connection:
                cursor = connection.execute(
                    "INSERT INTO tasks"
                    " (goal_id, description, duration_minutes, created_at, planned_for)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (
                        goal_id,
                        description,
                        duration_minutes,
                        _to_text(datetime.now()),
                        planned_for.isoformat() if planned_for else None,
                    ),
                )
                row = _find_task(connection, cursor.lastrowid)
        except sqlite3.IntegrityError as error:
            if error.sqlite_errorname != "SQLITE_CONSTRAINT_FOREIGNKEY":
                raise
            raise UnknownGoalError(f"There is no goal with id {goal_id}") from error
        return _to_task(row)

    def set_completed(self, task_id: int, completed_at: datetime | None) -> Task | None:
        with self.connect() as connection:
            connection.execute(
                "UPDATE tasks SET completed_at = ? WHERE id = ?",
                (_to_text(completed_at) if completed_at else None, task_id),
            )
            row = _find_task(connection, task_id)
        return _to_task(row) if row else None


def _table_exists(connection: sqlite3.Connection, name: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
    ).fetchone()
    return row is not None


def _find_task(connection: sqlite3.Connection, task_id: int) -> sqlite3.Row | None:
    return connection.execute(
        _SELECT_TASKS + "WHERE tasks.id = ?", (task_id,)
    ).fetchone()


# SQLite has no date type: dates are stored as text, such as 2026-12-28T18:30:00.
def _to_text(moment: datetime) -> str:
    return moment.isoformat(timespec="seconds")


def _to_goal(row: sqlite3.Row) -> Goal:
    return Goal(id=row["id"], domain=row["domain"], description=row["description"])


def _to_task(row: sqlite3.Row) -> Task:
    planned_for, completed_at = row["planned_for"], row["completed_at"]
    return Task(
        id=row["id"],
        goal_id=row["goal_id"],
        domain=row["domain"],
        description=row["description"],
        duration_minutes=row["duration_minutes"],
        created_at=datetime.fromisoformat(row["created_at"]),
        planned_for=date.fromisoformat(planned_for) if planned_for else None,
        completed_at=datetime.fromisoformat(completed_at) if completed_at else None,
    )
