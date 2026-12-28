from __future__ import annotations

from coach.storage.sqlite import SqliteDatabase


def add_sample_actions(database: SqliteDatabase) -> None:
    """Add one action for today to each sample goal (1 Chess, 2 Guitar, 3 Piano)."""
    database.create_action(1, "Play one slow game", 30)
    database.create_action(2, "Practise chord changes", 20)
    database.create_action(3, "Learn the first 8 bars", 30)
