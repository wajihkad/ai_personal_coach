from __future__ import annotations

# What the app needs from a database, whatever the technology behind it.
from typing import Protocol

from coach.models import Action, Status


class Database(Protocol):
    def init(self) -> None:
        """Create what is missing. Safe to call every time the app starts."""
        ...

    def list_today(self) -> list[Action]: ...

    def set_status(self, action_id: int, status: Status) -> Action | None:
        """Change the status and return the action, or None if the id is unknown."""
        ...
