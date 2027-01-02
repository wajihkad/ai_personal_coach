from __future__ import annotations

# The SQLite version of Storage (repositories.py): the connection and the transactions.
# The queries are in goals.py, tasks.py, routines.py and milestones.py.
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from coach.repositories import Transaction
from coach.storage.goals import SqliteGoals
from coach.storage.milestones import SqliteMilestones
from coach.storage.routines import SqliteRoutines
from coach.storage.schema import create_tables
from coach.storage.tasks import SqliteTasks


class SqliteDatabase:
    def __init__(self, path: Path) -> None:
        self._path = path

    def init(self) -> None:
        """Create the missing tables. A new database starts with sample goals."""
        with self.connect() as connection:
            create_tables(connection)

    @contextmanager
    def transaction(self) -> Iterator[Transaction]:
        with self.connect() as connection:
            yield Transaction(
                goals=SqliteGoals(connection),
                tasks=SqliteTasks(connection),
                routines=SqliteRoutines(connection),
                milestones=SqliteMilestones(connection),
            )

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
