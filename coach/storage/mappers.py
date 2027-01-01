from __future__ import annotations

# Converts between the rows of SQLite and the data of the app (models.py).
import sqlite3
from datetime import date, datetime

from coach.models import Goal, Milestone, Routine, Task


# SQLite has no date type: dates are stored as text, such as 2026-12-28T18:30:00.
def moment_to_text(moment: datetime) -> str:
    return moment.isoformat(timespec="seconds")


def day_to_text(day: date | None) -> str | None:
    return day.isoformat() if day else None


def to_goal(row: sqlite3.Row) -> Goal:
    return Goal(
        id=row["id"],
        domain=row["domain"],
        description=row["description"],
        tasks_left=row["tasks_left"],
    )


def to_task(row: sqlite3.Row) -> Task:
    planned_for, completed_at = row["planned_for"], row["completed_at"]
    return Task(
        id=row["id"],
        goal_id=row["goal_id"],
        domain=row["domain"],
        description=row["description"],
        duration_minutes=row["duration_minutes"],
        created_at=datetime.fromisoformat(row["created_at"]),
        planned_for=date.fromisoformat(planned_for) if planned_for else None,
        completed_at=datetime.fromisoformat(completed_at) if completed_at else None,
        routine_id=row["routine_id"],
    )


def to_routine(row: sqlite3.Row) -> Routine:
    return Routine(
        id=row["id"],
        goal_id=row["goal_id"],
        description=row["description"],
        duration_minutes=row["duration_minutes"],
        rrule=row["rrule"],
        starts_on=date.fromisoformat(row["starts_on"]),
        created_at=datetime.fromisoformat(row["created_at"]),
    )


def to_milestone(row: sqlite3.Row) -> Milestone:
    due_on, reached_on = row["due_on"], row["reached_on"]
    return Milestone(
        id=row["id"],
        goal_id=row["goal_id"],
        description=row["description"],
        due_on=date.fromisoformat(due_on) if due_on else None,
        reached_on=date.fromisoformat(reached_on) if reached_on else None,
    )
