from __future__ import annotations

# The SQLite version of the Database interface. Each method opens the database and
# calls the function that has the SQL, in goals.py, tasks.py or routines.py.
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from coach.models import Goal, Routine, RoutineDetails, Task, TaskDetails
from coach.storage import goals, routines, tasks
from coach.storage.schema import create_tables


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

    # Goals

    def list_goals(self) -> list[Goal]:
        with self.connect() as connection:
            return goals.list_all(connection)

    # Tasks

    def list_today(self, today: date) -> list[Task]:
        with self.connect() as connection:
            return tasks.list_today(connection, today)

    def list_completed(self, first: date, last: date) -> list[Task]:
        with self.connect() as connection:
            return tasks.list_completed(connection, first, last)

    def list_by_goal(self, goal_id: int) -> list[Task]:
        with self.connect() as connection:
            return tasks.list_by_goal(connection, goal_id)

    def create_task(self, details: TaskDetails) -> Task:
        with self.connect() as connection:
            return tasks.create(connection, details)

    def update_task(self, task_id: int, details: TaskDetails) -> Task | None:
        with self.connect() as connection:
            return tasks.update(connection, task_id, details)

    def delete_task(self, task_id: int) -> bool:
        with self.connect() as connection:
            return tasks.delete(connection, task_id)

    def set_completed(self, task_id: int, completed_at: datetime | None) -> Task | None:
        with self.connect() as connection:
            return tasks.set_completed(connection, task_id, completed_at)

    # Routines

    def create_routine_tasks(self, today: date) -> None:
        with self.connect() as connection:
            routines.create_tasks(connection, today)

    def list_routines(self, goal_id: int) -> list[Routine]:
        with self.connect() as connection:
            return routines.list_by_goal(connection, goal_id)

    def create_routine(self, details: RoutineDetails) -> Routine:
        with self.connect() as connection:
            return routines.create(connection, details)

    def update_routine(
        self, routine_id: int, details: RoutineDetails
    ) -> Routine | None:
        with self.connect() as connection:
            return routines.update(connection, routine_id, details)

    def delete_routine(self, routine_id: int) -> bool:
        with self.connect() as connection:
            return routines.delete(connection, routine_id)
