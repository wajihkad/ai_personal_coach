from __future__ import annotations

from datetime import date, datetime

from coach.models import TaskDetails
from coach.storage.sqlite import SqliteDatabase


def add_sample_tasks(database: SqliteDatabase) -> None:
    """Add one task for today to each sample goal (1 Chess, 2 Guitar, 3 Piano)."""
    today = date.today()
    database.create_task(TaskDetails(1, "Play one slow game", 30, today))
    database.create_task(TaskDetails(2, "Practise chord changes", 20, today))
    database.create_task(TaskDetails(3, "Learn the first 8 bars", 30, today))


def add_routine(database: SqliteDatabase, weekdays: str) -> None:
    """Add a guitar routine, such as "0,2" for Monday and Wednesday."""
    with database.connect() as connection:
        connection.execute(
            "INSERT INTO routines"
            " (goal_id, description, duration_minutes, weekdays, created_at)"
            " VALUES (2, 'Chords', 20, ?, ?)",
            (weekdays, datetime.now().isoformat()),
        )
