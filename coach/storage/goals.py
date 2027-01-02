from __future__ import annotations

# The SQL of the goals.
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from coach.models import Goal, GoalDetails
from coach.repositories import DuplicateGoalError, UnknownGoalError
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


@contextmanager
def _check_domain(domain: str) -> Iterator[None]:
    """Turn the unique error of SQLite into an error of the app."""
    try:
        yield
    except sqlite3.IntegrityError as error:
        if error.sqlite_errorname != "SQLITE_CONSTRAINT_UNIQUE":
            raise
        raise DuplicateGoalError(f"There is already a goal named {domain}") from error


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

    def create(self, details: GoalDetails) -> Goal:
        with _check_domain(details.domain):
            cursor = self._connection.execute(
                "INSERT INTO goals (domain, description) VALUES (?, ?)",
                (details.domain, details.description),
            )
        return Goal(
            id=cursor.lastrowid,
            domain=details.domain,
            description=details.description,
            tasks_left=0,  # a new goal has no tasks
        )

    def update(self, goal_id: int, details: GoalDetails) -> Goal | None:
        with _check_domain(details.domain):
            self._connection.execute(
                "UPDATE goals SET domain = ?, description = ? WHERE id = ?",
                (details.domain, details.description, goal_id),
            )
        return next((goal for goal in self.list_all() if goal.id == goal_id), None)

    def delete(self, goal_id: int) -> bool:
        cursor = self._connection.execute("DELETE FROM goals WHERE id = ?", (goal_id,))
        return cursor.rowcount > 0
