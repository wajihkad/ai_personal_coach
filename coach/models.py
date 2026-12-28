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


@dataclass
class Task:
    id: int
    goal_id: int
    domain: str
    description: str
    duration_minutes: int
    created_at: datetime
    planned_for: date | None  # when to do it, None = some day
    completed_at: datetime | None  # when it was done, None = not done yet
