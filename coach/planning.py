from __future__ import annotations

# The rules of the app: what can be done with the goals, the tasks, the routines
# and the milestones.
# No SQL and no JSON here. The API and the coach's tools both use the Planner.
from datetime import date, datetime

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
from coach.recurrence import happens_on
from coach.repositories import Storage


class RoutineTaskError(Exception):
    """This change is not allowed on the task of a routine."""


class Planner:
    """Each method is one transaction: everything in it is saved, or nothing is."""

    def __init__(self, storage: Storage) -> None:
        self._storage = storage

    def list_goals(self) -> list[Goal]:
        with self._storage.transaction() as saved:
            return saved.goals.list_all()

    def create_goal(self, details: GoalDetails) -> Goal:
        """Raises DuplicateGoalError if the domain is already used."""
        with self._storage.transaction() as saved:
            return saved.goals.create(details)

    def update_goal(self, goal_id: int, details: GoalDetails) -> Goal | None:
        """None if the goal is unknown. Raises DuplicateGoalError if another goal
        already has the domain."""
        with self._storage.transaction() as saved:
            return saved.goals.update(goal_id, details)

    def delete_goal(self, goal_id: int) -> bool:
        """Delete the goal and all it contains, what was done too. False if the goal is
        unknown."""
        with self._storage.transaction() as saved:
            saved.tasks.delete_by_goal(goal_id)
            for routine in saved.routines.list_by_goal(goal_id):
                # A task of this routine may have been moved to another goal: keep it.
                saved.tasks.detach_from_routine(routine.id)
                saved.routines.delete(routine.id)
            saved.milestones.delete_by_goal(goal_id)
            return saved.goals.delete(goal_id)

    def list_today(self, today: date) -> list[Task]:
        """What is left to do, planned for today or before, and what was done today."""
        with self._storage.transaction() as saved:
            return saved.tasks.list_today(today)

    def list_completed(self, first: date, last: date) -> list[Task]:
        """What was done between two days, both included. The most recent first."""
        with self._storage.transaction() as saved:
            return saved.tasks.list_completed(first, last)

    def list_by_goal(self, goal_id: int) -> list[Task]:
        """What is done, the most recent first, then what is left, the next first."""
        with self._storage.transaction() as saved:
            return saved.tasks.list_by_goal(goal_id)

    def create_task(self, details: TaskDetails) -> Task:
        """Raises UnknownGoalError if the goal is unknown."""
        with self._storage.transaction() as saved:
            return saved.tasks.create(details)

    def update_task(self, task_id: int, details: TaskDetails) -> Task | None:
        """None if the task is unknown. Raises UnknownGoalError if the goal is, and
        RoutineTaskError if the task of a routine would change day."""
        with self._storage.transaction() as saved:
            task = saved.tasks.find(task_id)
            if task is None:
                return None
            if task.routine_id is not None and task.planned_for != details.planned_for:
                raise RoutineTaskError("The task of a routine cannot change day")
            return saved.tasks.update(task_id, details)

    def delete_task(self, task_id: int) -> bool:
        """False if the task is unknown. Raises RoutineTaskError for a routine: its
        task would come back."""
        with self._storage.transaction() as saved:
            task = saved.tasks.find(task_id)
            if task is None:
                return False
            if task.routine_id is not None:
                raise RoutineTaskError("The task of a routine cannot be deleted")
            return saved.tasks.delete(task_id)

    def set_completed(self, task_id: int, completed_at: datetime | None) -> Task | None:
        """Mark the task as done, or not done with None. None if the id is unknown."""
        with self._storage.transaction() as saved:
            return saved.tasks.set_completed(task_id, completed_at)

    def create_routine_tasks(self, today: date) -> None:
        """Create today's task of each routine, in place of the one that was missed.
        Calling it again changes nothing."""
        with self._storage.transaction() as saved:
            for routine in saved.routines.list_all():
                if happens_on(routine.rrule, routine.starts_on, today):
                    saved.tasks.delete_missed(routine.id, today)
                    saved.tasks.create_from_routine(routine.id, today)

    def list_routines(self, goal_id: int) -> list[Routine]:
        with self._storage.transaction() as saved:
            return saved.routines.list_by_goal(goal_id)

    def create_routine(self, details: RoutineDetails) -> Routine:
        """Raises UnknownGoalError if the goal is unknown."""
        with self._storage.transaction() as saved:
            return saved.routines.create(details)

    def update_routine(
        self, routine_id: int, details: RoutineDetails
    ) -> Routine | None:
        """Its unfinished task is deleted: create_routine_tasks() creates it again if it
        is still for today. None if the routine is unknown. Raises UnknownGoalError if
        the goal is."""
        with self._storage.transaction() as saved:
            routine = saved.routines.update(routine_id, details)
            saved.tasks.delete_unfinished(routine_id)
            return routine

    def delete_routine(self, routine_id: int) -> bool:
        """Its unfinished task is deleted. What was done stays in History, as single
        tasks. False if the routine is unknown."""
        with self._storage.transaction() as saved:
            saved.tasks.delete_unfinished(routine_id)
            saved.tasks.detach_from_routine(routine_id)
            return saved.routines.delete(routine_id)

    def list_milestones(self, goal_id: int) -> list[Milestone]:
        """What is reached, the oldest first, then what is not, the next first."""
        with self._storage.transaction() as saved:
            return saved.milestones.list_by_goal(goal_id)

    def create_milestone(self, details: MilestoneDetails) -> Milestone:
        """Raises UnknownGoalError if the goal is unknown."""
        with self._storage.transaction() as saved:
            return saved.milestones.create(details)

    def update_milestone(
        self, milestone_id: int, details: MilestoneDetails
    ) -> Milestone | None:
        """None if the milestone is unknown. Raises UnknownGoalError if the goal is."""
        with self._storage.transaction() as saved:
            return saved.milestones.update(milestone_id, details)

    def set_reached(
        self, milestone_id: int, reached_on: date | None
    ) -> Milestone | None:
        """Mark it as reached, or not reached with None. None if the id is unknown."""
        with self._storage.transaction() as saved:
            return saved.milestones.set_reached(milestone_id, reached_on)

    def delete_milestone(self, milestone_id: int) -> bool:
        """False if the milestone is unknown."""
        with self._storage.transaction() as saved:
            return saved.milestones.delete(milestone_id)
