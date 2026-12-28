from __future__ import annotations

# The data of the app, shared by the API, the agent and the storage.
# Plain dataclasses: no SQL and no JSON here.
from dataclasses import dataclass
from datetime import date, datetime


@dataclass
class Goal:
    id: int
    domain: str
    description: str
    tasks_left: int  # how many of its tasks are not done yet


@dataclass
class TaskDetails:
    """What the user or the coach can write in a task."""

    goal_id: int
    description: str
    duration_minutes: int
    planned_for: date | None  # when to do it, None = some day


@dataclass
class Task(TaskDetails):
    """A saved task: its details, and what the app adds."""

    id: int
    domain: str
    created_at: datetime
    completed_at: datetime | None  # when it was done, None = not done yet
