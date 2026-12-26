from __future__ import annotations

# Opens the SQLite database and creates its table.
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date

from coach.config import settings

_CREATE_ACTIONS = """
CREATE TABLE IF NOT EXISTS actions (
    id               INTEGER PRIMARY KEY,
    date             TEXT    NOT NULL,
    domain           TEXT    NOT NULL,
    description      TEXT    NOT NULL,
    duration_minutes INTEGER NOT NULL,
    status           TEXT    NOT NULL DEFAULT 'pending'
)
"""

_SAMPLE_ACTIONS = [
    ("Chess", "Play one slow game", 30),
    ("Guitar", "Practise chord changes", 20),
    ("Piano", "Learn the first 8 bars", 30),
]


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    """Open the database, save the changes if all went well, then close it."""
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(settings.data_dir / "coach.db")
    connection.row_factory = sqlite3.Row  # lets us write row["domain"]
    try:
        with connection:  # commits, or rolls back on error
            yield connection
    finally:
        connection.close()


def init_db() -> None:
    """Create the table, and add sample actions for today if it is empty."""
    with connect() as connection:
        connection.execute(_CREATE_ACTIONS)
        count = connection.execute("SELECT COUNT(*) FROM actions").fetchone()[0]
        if count == 0:
            today = date.today().isoformat()
            connection.executemany(
                "INSERT INTO actions (date, domain, description, duration_minutes) "
                "VALUES (?, ?, ?, ?)",
                [(today, *sample) for sample in _SAMPLE_ACTIONS],
            )
