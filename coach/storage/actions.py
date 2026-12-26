from __future__ import annotations

# Read and update actions in SQLite.
import sqlite3
from datetime import date

from coach.models import Action, Status
from coach.storage.db import connect


def list_today() -> list[Action]:
    with connect() as connection:
        rows = connection.execute(
            "SELECT * FROM actions WHERE date = ? ORDER BY id",
            (date.today().isoformat(),),
        ).fetchall()
    return [_to_action(row) for row in rows]


def set_status(action_id: int, status: Status) -> Action | None:
    """Change the status and return the action, or None if the id is unknown."""
    with connect() as connection:
        connection.execute(
            "UPDATE actions SET status = ? WHERE id = ?",
            (status.value, action_id),
        )
        row = connection.execute(
            "SELECT * FROM actions WHERE id = ?", (action_id,)
        ).fetchone()
    return _to_action(row) if row else None


def _to_action(row: sqlite3.Row) -> Action:
    return Action(
        id=row["id"],
        domain=row["domain"],
        description=row["description"],
        duration_minutes=row["duration_minutes"],
        status=Status(row["status"]),
    )
