from __future__ import annotations

# The SQL of the tasks.
import sqlite3
from datetime import date, datetime

from coach.models import Task, TaskDetails
from coach.storage.goals import check_goal
from coach.storage.mappers import day_to_text, moment_to_text, to_task

# Each task with the domain of its goal. Add a WHERE to choose which tasks.
_SELECT_TASKS = """
SELECT tasks.*, goals.domain
FROM tasks
JOIN goals ON goals.id = tasks.goal_id
"""

# If the task of the day is already there, the unique index refuses a second one
# and we do nothing.
_CREATE_FROM_ROUTINE = """
INSERT INTO tasks
    (goal_id, description, duration_minutes, created_at, planned_for, routine_id)
SELECT goal_id, description, duration_minutes, :now, :day, id
FROM routines
WHERE id = :routine_id
ON CONFLICT DO NOTHING
"""


class SqliteTasks:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def find(self, task_id: int) -> Task | None:
        found = self._select("WHERE tasks.id = :id", {"id": task_id})
        return found[0] if found else None

    def list_today(self, today: date) -> list[Task]:
        return self._select(
            """
            WHERE (tasks.completed_at IS NULL AND tasks.planned_for <= :today)
               OR date(tasks.completed_at) = :today
            ORDER BY tasks.planned_for, tasks.id
            """,
            {"today": today.isoformat()},
        )

    def list_completed(self, first: date, last: date) -> list[Task]:
        return self._select(
            """
            WHERE date(tasks.completed_at) BETWEEN :first AND :last
            ORDER BY tasks.completed_at DESC, tasks.id DESC
            """,
            {"first": first.isoformat(), "last": last.isoformat()},
        )

    def list_by_goal(self, goal_id: int) -> list[Task]:
        # "planned_for IS NULL" is 0 or 1: the tasks without a date go last.
        return self._select(
            """
            WHERE tasks.goal_id = :goal_id
            ORDER BY tasks.completed_at DESC,
                     tasks.planned_for IS NULL, tasks.planned_for, tasks.id
            """,
            {"goal_id": goal_id},
        )

    def create(self, details: TaskDetails) -> Task:
        with check_goal(details.goal_id):
            cursor = self._connection.execute(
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
        return self.find(cursor.lastrowid)

    def update(self, task_id: int, details: TaskDetails) -> Task | None:
        with check_goal(details.goal_id):
            self._connection.execute(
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
        return self.find(task_id)

    def delete(self, task_id: int) -> bool:
        cursor = self._connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        return cursor.rowcount > 0

    def delete_by_goal(self, goal_id: int) -> None:
        self._connection.execute("DELETE FROM tasks WHERE goal_id = ?", (goal_id,))

    def set_completed(self, task_id: int, completed_at: datetime | None) -> Task | None:
        self._connection.execute(
            "UPDATE tasks SET completed_at = ? WHERE id = ?",
            (moment_to_text(completed_at) if completed_at else None, task_id),
        )
        return self.find(task_id)

    def create_from_routine(self, routine_id: int, day: date) -> None:
        self._connection.execute(
            _CREATE_FROM_ROUTINE,
            {
                "routine_id": routine_id,
                "day": day.isoformat(),
                "now": moment_to_text(datetime.now()),
            },
        )

    def delete_missed(self, routine_id: int, today: date) -> None:
        self._connection.execute(
            """
            DELETE FROM tasks
            WHERE routine_id = ? AND completed_at IS NULL AND planned_for < ?
            """,
            (routine_id, today.isoformat()),
        )

    def delete_unfinished(self, routine_id: int) -> None:
        self._connection.execute(
            "DELETE FROM tasks WHERE routine_id = ? AND completed_at IS NULL",
            (routine_id,),
        )

    def detach_from_routine(self, routine_id: int) -> None:
        self._connection.execute(
            "UPDATE tasks SET routine_id = NULL WHERE routine_id = ?", (routine_id,)
        )

    def _select(self, where: str, values: dict) -> list[Task]:
        """`where` is SQL written in this file. What the user typed goes in `values`."""
        rows = self._connection.execute(_SELECT_TASKS + where, values).fetchall()
        return [to_task(row) for row in rows]
