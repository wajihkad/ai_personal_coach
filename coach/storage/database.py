from __future__ import annotations

# What the app needs from a database, whatever the technology behind it.
from typing import Protocol

from coach.models import Action, Goal, Status


class UnknownGoalError(Exception):
    """The action points to a goal that does not exist."""


class Database(Protocol):
    def init(self) -> None:
        """Create what is missing. Safe to call every time the app starts."""
        ...

    def list_goals(self) -> list[Goal]: ...

    def list_today(self) -> list[Action]: ...

    def create_action(
        self, goal_id: int, description: str, duration_minutes: int
    ) -> Action:
        """Add an action for today. Raises UnknownGoalError if the goal is unknown."""
        ...

    def set_status(self, action_id: int, status: Status) -> Action | None:
        """Change the status and return the action, or None if the id is unknown."""
        ...
