from __future__ import annotations

# The SQL of the goals.
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from coach.models import Goal
from coach.storage.database import UnknownGoalError
from coach.storage.mappers import to_goal


@contextmanager
def check_goal(goal_id: int) -> Iterator[None]:
    """Turn the foreign key error of SQLite into an error of the app."""
    try:
        yield
    except sqlite3.IntegrityError as error:
        if error.sqlite_errorname != "SQLITE_CONSTRAINT_FOREIGNKEY":
            raise
        raise UnknownGoalError(f"There is no goal with id {goal_id}") from error


class SqliteGoals:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def list_all(self) -> list[Goal]:
        rows = self._connection.execute(
            """
            SELECT goals.*, COUNT(tasks.id) AS tasks_left
            FROM goals
            LEFT JOIN tasks ON tasks.goal_id = goals.id AND tasks.completed_at IS NULL
            GROUP BY goals.id
            ORDER BY goals.id
            """
        ).fetchall()
        return [to_goal(row) for row in rows]
