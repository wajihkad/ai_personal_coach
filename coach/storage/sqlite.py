from __future__ import annotations

# The SQLite version of the Database interface. The tables are in schema.py.
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from coach.models import Goal, Routine, RoutineDetails, Task, TaskDetails
from coach.recurrence import happens_on
from coach.storage.database import RoutineTaskError, UnknownGoalError
from coach.storage.mappers import (
    day_to_text,
    moment_to_text,
    to_goal,
    to_routine,
    to_task,
)
from coach.storage.schema import create_tables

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

_SELECT_GOALS = """
SELECT goals.*, COUNT(tasks.id) AS tasks_left
FROM goals
LEFT JOIN tasks ON tasks.goal_id = goals.id AND tasks.completed_at IS NULL
GROUP BY goals.id
ORDER BY goals.id
"""

# Each task with the domain of its goal. Add a WHERE to choose which tasks.
_SELECT_TASKS = """
SELECT tasks.*, goals.domain
FROM tasks
JOIN goals ON goals.id = tasks.goal_id
"""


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
            create_tables(connection)

    def list_goals(self) -> list[Goal]:
        with self.connect() as connection:
            rows = connection.execute(_SELECT_GOALS).fetchall()
        return [to_goal(row) for row in rows]

    def create_routine_tasks(self, today: date) -> None:
        now = moment_to_text(datetime.now())
        with self.connect() as connection:
            rows = connection.execute("SELECT * FROM routines").fetchall()
            for routine in [to_routine(row) for row in rows]:
                if happens_on(routine.rrule, routine.starts_on, today):
                    values = {"routine_id": routine.id, "today": today.isoformat()}
                    connection.execute(_DELETE_MISSED_TASK, values)
                    connection.execute(_CREATE_ROUTINE_TASK, values | {"now": now})

    def list_today(self, today: date) -> list[Task]:
        return self._list_tasks(
            """
            WHERE (tasks.completed_at IS NULL AND tasks.planned_for <= :today)
               OR date(tasks.completed_at) = :today
            ORDER BY tasks.planned_for, tasks.id
            """,
            {"today": today.isoformat()},
        )

    def list_completed(self, first: date, last: date) -> list[Task]:
        return self._list_tasks(
            """
            WHERE date(tasks.completed_at) BETWEEN :first AND :last
            ORDER BY tasks.completed_at DESC, tasks.id DESC
            """,
            {"first": first.isoformat(), "last": last.isoformat()},
        )

    def list_by_goal(self, goal_id: int) -> list[Task]:
        # "planned_for IS NULL" is 0 or 1: the tasks without a date go last.
        return self._list_tasks(
            """
            WHERE tasks.goal_id = :goal_id
            ORDER BY tasks.completed_at DESC,
                     tasks.planned_for IS NULL, tasks.planned_for, tasks.id
            """,
            {"goal_id": goal_id},
        )

    def _list_tasks(self, where: str, values: dict) -> list[Task]:
        """`where` is SQL written in this file. What the user typed goes in `values`."""
        with self.connect() as connection:
            rows = connection.execute(_SELECT_TASKS + where, values).fetchall()
        return [to_task(row) for row in rows]

    def create_task(self, details: TaskDetails) -> Task:
        with _check_goal(details.goal_id), self.connect() as connection:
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
            row = _find_task(connection, cursor.lastrowid)
        return to_task(row)

    def update_task(self, task_id: int, details: TaskDetails) -> Task | None:
        new_day = day_to_text(details.planned_for)
        with _check_goal(details.goal_id), self.connect() as connection:
            task = _find_task(connection, task_id)
            if task is None:
                return None
            if task["routine_id"] is not None and task["planned_for"] != new_day:
                raise RoutineTaskError("The task of a routine cannot change day")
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
                    new_day,
                    task_id,
                ),
            )
            row = _find_task(connection, task_id)
        return to_task(row)

    def delete_task(self, task_id: int) -> bool:
        with self.connect() as connection:
            task = _find_task(connection, task_id)
            if task is None:
                return False
            if task["routine_id"] is not None:
                raise RoutineTaskError("The task of a routine cannot be deleted")
            connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        return True

    def set_completed(self, task_id: int, completed_at: datetime | None) -> Task | None:
        with self.connect() as connection:
            connection.execute(
                "UPDATE tasks SET completed_at = ? WHERE id = ?",
                (moment_to_text(completed_at) if completed_at else None, task_id),
            )
            row = _find_task(connection, task_id)
        return to_task(row) if row else None

    def list_routines(self, goal_id: int) -> list[Routine]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM routines WHERE goal_id = ? ORDER BY id", (goal_id,)
            ).fetchall()
        return [to_routine(row) for row in rows]

    def create_routine(self, details: RoutineDetails) -> Routine:
        with _check_goal(details.goal_id), self.connect() as connection:
            cursor = connection.execute(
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
            row = _find_routine(connection, cursor.lastrowid)
        return to_routine(row)

    def update_routine(
        self, routine_id: int, details: RoutineDetails
    ) -> Routine | None:
        with _check_goal(details.goal_id), self.connect() as connection:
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
            row = _find_routine(connection, routine_id)
        return to_routine(row) if row else None

    def delete_routine(self, routine_id: int) -> bool:
        with self.connect() as connection:
            _delete_unfinished_tasks(connection, routine_id)
            # The finished tasks stay in History, as single tasks.
            connection.execute(
                "UPDATE tasks SET routine_id = NULL WHERE routine_id = ?", (routine_id,)
            )
            cursor = connection.execute(
                "DELETE FROM routines WHERE id = ?", (routine_id,)
            )
        return cursor.rowcount > 0


@contextmanager
def _check_goal(goal_id: int) -> Iterator[None]:
    """Turn the foreign key error of SQLite into an error of the app."""
    try:
        yield
    except sqlite3.IntegrityError as error:
        if error.sqlite_errorname != "SQLITE_CONSTRAINT_FOREIGNKEY":
            raise
        raise UnknownGoalError(f"There is no goal with id {goal_id}") from error


def _find_task(connection: sqlite3.Connection, task_id: int) -> sqlite3.Row | None:
    return connection.execute(
        _SELECT_TASKS + "WHERE tasks.id = ?", (task_id,)
    ).fetchone()


def _find_routine(
    connection: sqlite3.Connection, routine_id: int
) -> sqlite3.Row | None:
    return connection.execute(
        "SELECT * FROM routines WHERE id = ?", (routine_id,)
    ).fetchone()


def _delete_unfinished_tasks(connection: sqlite3.Connection, routine_id: int) -> None:
    connection.execute(
        "DELETE FROM tasks WHERE routine_id = ? AND completed_at IS NULL", (routine_id,)
    )
