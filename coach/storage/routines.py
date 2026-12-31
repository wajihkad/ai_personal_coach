from __future__ import annotations

# The SQL of the routines, and of the tasks they create.
import sqlite3
from datetime import date, datetime

from coach.models import Routine, RoutineDetails
from coach.recurrence import happens_on
from coach.storage.goals import check_goal
from coach.storage.mappers import day_to_text, moment_to_text, to_routine

# A missed task stays until the next one replaces it. What was done is never deleted.
_DELETE_MISSED_TASK = """
DELETE FROM tasks
WHERE routine_id = :routine_id AND completed_at IS NULL AND planned_for < :today
"""

# If the task of the day is already there, the unique index refuses a second one
# and we do nothing.
_CREATE_ROUTINE_TASK = """
INSERT INTO tasks
    (goal_id, description, duration_minutes, created_at, planned_for, routine_id)
SELECT goal_id, description, duration_minutes, :now, :today, id
FROM routines
WHERE id = :routine_id
ON CONFLICT DO NOTHING
"""


def create_tasks(connection: sqlite3.Connection, today: date) -> None:
    now = moment_to_text(datetime.now())
    rows = connection.execute("SELECT * FROM routines").fetchall()
    for routine in [to_routine(row) for row in rows]:
        if happens_on(routine.rrule, routine.starts_on, today):
            values = {"routine_id": routine.id, "today": today.isoformat()}
            connection.execute(_DELETE_MISSED_TASK, values)
            connection.execute(_CREATE_ROUTINE_TASK, values | {"now": now})


def list_by_goal(connection: sqlite3.Connection, goal_id: int) -> list[Routine]:
    rows = connection.execute(
        "SELECT * FROM routines WHERE goal_id = ? ORDER BY id", (goal_id,)
    ).fetchall()
    return [to_routine(row) for row in rows]


def create(connection: sqlite3.Connection, details: RoutineDetails) -> Routine:
    with check_goal(details.goal_id):
        cursor = connection.execute(
            """
            INSERT INTO routines
                (goal_id, description, duration_minutes, rrule, starts_on, created_at)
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
    return _find(connection, cursor.lastrowid)


def update(
    connection: sqlite3.Connection, routine_id: int, details: RoutineDetails
) -> Routine | None:
    with check_goal(details.goal_id):
        connection.execute(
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
    _delete_unfinished_tasks(connection, routine_id)
    return _find(connection, routine_id)


def delete(connection: sqlite3.Connection, routine_id: int) -> bool:
    _delete_unfinished_tasks(connection, routine_id)
    # The finished tasks stay in History, as single tasks.
    connection.execute(
        "UPDATE tasks SET routine_id = NULL WHERE routine_id = ?", (routine_id,)
    )
    cursor = connection.execute("DELETE FROM routines WHERE id = ?", (routine_id,))
    return cursor.rowcount > 0


def _find(connection: sqlite3.Connection, routine_id: int) -> Routine | None:
    row = connection.execute(
        "SELECT * FROM routines WHERE id = ?", (routine_id,)
    ).fetchone()
    return to_routine(row) if row else None


def _delete_unfinished_tasks(connection: sqlite3.Connection, routine_id: int) -> None:
    connection.execute(
        "DELETE FROM tasks WHERE routine_id = ? AND completed_at IS NULL", (routine_id,)
    )
