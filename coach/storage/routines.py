from __future__ import annotations

# The SQL of the routines.
import sqlite3
from datetime import datetime

from coach.models import Routine, RoutineDetails
from coach.storage.goals import check_goal
from coach.storage.mappers import day_to_text, moment_to_text, to_routine


class SqliteRoutines:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def list_all(self) -> list[Routine]:
        rows = self._connection.execute("SELECT * FROM routines").fetchall()
        return [to_routine(row) for row in rows]

    def list_by_goal(self, goal_id: int) -> list[Routine]:
        rows = self._connection.execute(
            "SELECT * FROM routines WHERE goal_id = ? ORDER BY id", (goal_id,)
        ).fetchall()
        return [to_routine(row) for row in rows]

    def create(self, details: RoutineDetails) -> Routine:
        with check_goal(details.goal_id):
            cursor = self._connection.execute(
                """
                INSERT INTO routines
                    (goal_id, description, duration_minutes, rrule, starts_on,
                     created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    details.goal_id,
                    details.description,
                    details.duration_minutes,
                    details.rrule,
                    day_to_text(details.starts_on),
                    moment_to_text(datetime.now()),
                ),
            )
        return self._find(cursor.lastrowid)

    def update(self, routine_id: int, details: RoutineDetails) -> Routine | None:
        with check_goal(details.goal_id):
            self._connection.execute(
                """
                UPDATE routines
                SET goal_id = ?, description = ?, duration_minutes = ?,
                    rrule = ?, starts_on = ?
                WHERE id = ?
                """,
                (
                    details.goal_id,
                    details.description,
                    details.duration_minutes,
                    details.rrule,
                    day_to_text(details.starts_on),
                    routine_id,
                ),
            )
        return self._find(routine_id)

    def delete(self, routine_id: int) -> bool:
        cursor = self._connection.execute(
            "DELETE FROM routines WHERE id = ?", (routine_id,)
        )
        return cursor.rowcount > 0

    def _find(self, routine_id: int) -> Routine | None:
        row = self._connection.execute(
            "SELECT * FROM routines WHERE id = ?", (routine_id,)
        ).fetchone()
        return to_routine(row) if row else None
