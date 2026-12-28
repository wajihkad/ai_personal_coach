from __future__ import annotations

# What the app needs from a database, whatever the technology behind it.
from datetime import date, datetime
from typing import Protocol

from coach.models import Goal, Task


class UnknownGoalError(Exception):
    """The task points to a goal that does not exist."""


class Database(Protocol):
    def init(self) -> None:
        """Create what is missing. Safe to call every time the app starts."""
        ...

    def list_goals(self) -> list[Goal]: ...

    def list_today(self, today: date) -> list[Task]:
        """What is left to do, planned for today or before, and what was done today."""
        ...

    def create_task(
        self,
        goal_id: int,
        description: str,
        duration_minutes: int,
        planned_for: date | None,
    ) -> Task:
        """Raises UnknownGoalError if the goal is unknown."""
        ...

    def set_completed(self, task_id: int, completed_at: datetime | None) -> Task | None:
        """Mark the task as done, or not done with None. None if the id is unknown."""
        ...
