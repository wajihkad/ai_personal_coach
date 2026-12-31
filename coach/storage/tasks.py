from __future__ import annotations

# The SQL of the tasks.
import sqlite3
from datetime import date, datetime

from coach.models import Task, TaskDetails
from coach.storage.database import RoutineTaskError
from coach.storage.goals import check_goal
from coach.storage.mappers import day_to_text, moment_to_text, to_task

# Each task with the domain of its goal. Add a WHERE to choose which tasks.
_SELECT_TASKS = """
SELECT tasks.*, goals.domain
FROM tasks
JOIN goals ON goals.id = tasks.goal_id
"""


def list_today(connection: sqlite3.Connection, today: date) -> list[Task]:
    return _select(
        connection,
        """
        WHERE (tasks.completed_at IS NULL AND tasks.planned_for <= :today)
           OR date(tasks.completed_at) = :today
        ORDER BY tasks.planned_for, tasks.id
        """,
        {"today": today.isoformat()},
    )


def list_completed(
    connection: sqlite3.Connection, first: date, last: date
) -> list[Task]:
    return _select(
        connection,
        """
        WHERE date(tasks.completed_at) BETWEEN :first AND :last
        ORDER BY tasks.completed_at DESC, tasks.id DESC
        """,
        {"first": first.isoformat(), "last": last.isoformat()},
    )


def list_by_goal(connection: sqlite3.Connection, goal_id: int) -> list[Task]:
    # "planned_for IS NULL" is 0 or 1: the tasks without a date go last.
    return _select(
        connection,
        """
        WHERE tasks.goal_id = :goal_id
        ORDER BY tasks.completed_at DESC,
                 tasks.planned_for IS NULL, tasks.planned_for, tasks.id
        """,
        {"goal_id": goal_id},
    )


def create(connection: sqlite3.Connection, details: TaskDetails) -> Task:
    with check_goal(details.goal_id):
        cursor = connection.execute(
            """
            INSERT INTO tasks
                (goal_id, description, duration_minutes, created_at, planned_for)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                details.goal_id,
                details.description,
                details.duration_minutes,
                moment_to_text(datetime.now()),
                day_to_text(details.planned_for),
            ),
        )
    return _find(connection, cursor.lastrowid)


def update(
    connection: sqlite3.Connection, task_id: int, details: TaskDetails
) -> Task | None:
    task = _find(connection, task_id)
    if task is None:
        return None
    if task.routine_id is not None and task.planned_for != details.planned_for:
        raise RoutineTaskError("The task of a routine cannot change day")
    with check_goal(details.goal_id):
        connection.execute(
            """
            UPDATE tasks
            SET goal_id = ?, description = ?, duration_minutes = ?, planned_for = ?
            WHERE id = ?
            """,
            (
                details.goal_id,
                details.description,
                details.duration_minutes,
                day_to_text(details.planned_for),
                task_id,
            ),
        )
    return _find(connection, task_id)


def delete(connection: sqlite3.Connection, task_id: int) -> bool:
    task = _find(connection, task_id)
    if task is None:
        return False
    if task.routine_id is not None:
        raise RoutineTaskError("The task of a routine cannot be deleted")
    connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    return True


def set_completed(
    connection: sqlite3.Connection, task_id: int, completed_at: datetime | None
) -> Task | None:
    connection.execute(
        "UPDATE tasks SET completed_at = ? WHERE id = ?",
        (moment_to_text(completed_at) if completed_at else None, task_id),
    )
    return _find(connection, task_id)


def _find(connection: sqlite3.Connection, task_id: int) -> Task | None:
    found = _select(connection, "WHERE tasks.id = :id", {"id": task_id})
    return found[0] if found else None


def _select(connection: sqlite3.Connection, where: str, values: dict) -> list[Task]:
    """`where` is SQL written in this file. What the user typed goes in `values`."""
    rows = connection.execute(_SELECT_TASKS + where, values).fetchall()
    return [to_task(row) for row in rows]
