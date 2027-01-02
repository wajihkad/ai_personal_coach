from __future__ import annotations

# What the app needs to keep its data, whatever the technology behind it.
# storage/ is the SQLite version.
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from coach.models import (
    Goal,
    GoalDetails,
    Milestone,
    MilestoneDetails,
    Routine,
    RoutineDetails,
    Task,
    TaskDetails,
)


class UnknownGoalError(Exception):
    """A task, a routine or a milestone points to a goal that does not exist."""


class DuplicateGoalError(Exception):
    """There is already a goal with this domain."""


class GoalRepository(Protocol):
    def list_all(self) -> list[Goal]: ...

    def create(self, details: GoalDetails) -> Goal:
        """Raises DuplicateGoalError if the domain is already used."""
        ...

    def update(self, goal_id: int, details: GoalDetails) -> Goal | None:
        """Raises DuplicateGoalError if another goal already has the domain."""
        ...

    def delete(self, goal_id: int) -> bool:
        """Nothing may still point to the goal: delete what it contains before."""
        ...


class TaskRepository(Protocol):
    def find(self, task_id: int) -> Task | None: ...

    def list_today(self, today: date) -> list[Task]: ...

    def list_completed(self, first: date, last: date) -> list[Task]: ...

    def list_by_goal(self, goal_id: int) -> list[Task]: ...

    def create(self, details: TaskDetails) -> Task:
        """Raises UnknownGoalError if the goal is unknown."""
        ...

    def update(self, task_id: int, details: TaskDetails) -> Task | None:
        """Raises UnknownGoalError if the goal is unknown."""
        ...

    def set_completed(
        self, task_id: int, completed_at: datetime | None
    ) -> Task | None: ...

    def delete(self, task_id: int) -> bool: ...

    def delete_by_goal(self, goal_id: int) -> None:
        """Delete all the tasks of a goal, the finished ones too."""
        ...

    def create_from_routine(self, routine_id: int, day: date) -> None:
        """Does nothing if the routine already has a task on this day."""
        ...

    def delete_missed(self, routine_id: int, today: date) -> None:
        """Delete the unfinished tasks of a routine planned before today."""
        ...

    def delete_unfinished(self, routine_id: int) -> None:
        """Delete all the unfinished tasks of a routine."""
        ...

    def detach_from_routine(self, routine_id: int) -> None:
        """The tasks of this routine become single tasks."""
        ...


class RoutineRepository(Protocol):
    def list_all(self) -> list[Routine]: ...

    def list_by_goal(self, goal_id: int) -> list[Routine]: ...

    def create(self, details: RoutineDetails) -> Routine:
        """Raises UnknownGoalError if the goal is unknown."""
        ...

    def update(self, routine_id: int, details: RoutineDetails) -> Routine | None:
        """Raises UnknownGoalError if the goal is unknown."""
        ...

    def delete(self, routine_id: int) -> bool: ...


class MilestoneRepository(Protocol):
    def list_by_goal(self, goal_id: int) -> list[Milestone]: ...

    def create(self, details: MilestoneDetails) -> Milestone:
        """Raises UnknownGoalError if the goal is unknown."""
        ...

    def update(self, milestone_id: int, details: MilestoneDetails) -> Milestone | None:
        """Raises UnknownGoalError if the goal is unknown."""
        ...

    def set_reached(
        self, milestone_id: int, reached_on: date | None
    ) -> Milestone | None: ...

    def delete(self, milestone_id: int) -> bool: ...

    def delete_by_goal(self, goal_id: int) -> None: ...


@dataclass(frozen=True)
class Transaction:
    """The data of the app, during one transaction."""

    goals: GoalRepository
    tasks: TaskRepository
    routines: RoutineRepository
    milestones: MilestoneRepository


class Storage(Protocol):
    def init(self) -> None:
        """Create what is missing. Safe to call every time the app starts."""
        ...

    def transaction(self) -> AbstractContextManager[Transaction]:
        """All the changes are saved at the end, or none if there was an error."""
        ...
