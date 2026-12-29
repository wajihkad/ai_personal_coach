from __future__ import annotations

# What the app needs from a database, whatever the technology behind it.
from datetime import date, datetime
from typing import Protocol

from coach.models import Goal, Routine, RoutineDetails, Task, TaskDetails


class UnknownGoalError(Exception):
    """The task or the routine points to a goal that does not exist."""


class RoutineTaskError(Exception):
    """This change is not allowed on the task of a routine."""


class Database(Protocol):
    def init(self) -> None:
        """Create what is missing. Safe to call every time the app starts."""
        ...

    def list_goals(self) -> list[Goal]: ...

    def create_routine_tasks(self, today: date) -> None:
        """Create today's task of each routine, in place of the one that was missed.
        Calling it again changes nothing."""
        ...

    def list_today(self, today: date) -> list[Task]:
        """What is left to do, planned for today or before, and what was done today."""
        ...

    def list_completed(self, first: date, last: date) -> list[Task]:
        """What was done between two days, both included. The most recent first."""
        ...

    def list_by_goal(self, goal_id: int) -> list[Task]:
        """What is done, the most recent first, then what is left, the next first."""
        ...

    def create_task(self, details: TaskDetails) -> Task:
        """Raises UnknownGoalError if the goal is unknown."""
        ...

    def update_task(self, task_id: int, details: TaskDetails) -> Task | None:
        """None if the task is unknown. Raises UnknownGoalError if the goal is, and
        RoutineTaskError if the task of a routine would change day."""
        ...

    def delete_task(self, task_id: int) -> bool:
        """False if the task is unknown. Raises RoutineTaskError for a routine."""
        ...

    def set_completed(self, task_id: int, completed_at: datetime | None) -> Task | None:
        """Mark the task as done, or not done with None. None if the id is unknown."""
        ...

    def list_routines(self, goal_id: int) -> list[Routine]: ...

    def create_routine(self, details: RoutineDetails) -> Routine:
        """Raises UnknownGoalError if the goal is unknown."""
        ...

    def update_routine(
        self, routine_id: int, details: RoutineDetails
    ) -> Routine | None:
        """Its unfinished task is deleted, and created again if it is still for today.
        None if the routine is unknown. Raises UnknownGoalError if the goal is."""
        ...

    def delete_routine(self, routine_id: int) -> bool:
        """Its unfinished task is deleted, what was done is kept. False if unknown."""
        ...
