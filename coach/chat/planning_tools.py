from __future__ import annotations

# The tools the coach uses to manage the tasks, the routines and the mini goals. The
# model reads the docstrings and the Field descriptions, so write them for it.
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from typing import Annotated

from pydantic import AfterValidator, Field

from coach.chat.tool import Tool, ToolError, tool
from coach.models import (
    Goal,
    Milestone,
    MilestoneDetails,
    Routine,
    RoutineDetails,
    Task,
    TaskDetails,
)
from coach.planning import Planner, RoutineTaskError
from coach.recurrence import check_rrule
from coach.repositories import UnknownGoalError

GoalId = Annotated[
    int, Field(description="An id returned by list_goals. Never guess it.")
]
TaskId = Annotated[
    int, Field(description="An id returned by list_today or list_open_tasks.")
]
Description = Annotated[
    str, Field(min_length=1, description="A few words. Example: Play one slow game")
]
Minutes = Annotated[int, Field(ge=5)]
PlannedFor = Annotated[
    date | None, Field(description="The day to do it, or null for some day.")
]
RoutineId = Annotated[int, Field(description="An id returned by list_routines.")]
Rrule = Annotated[
    str,
    AfterValidator(check_rrule),
    Field(
        description="When it happens, as an iCalendar RRULE without hours. "
        "Examples: FREQ=DAILY or FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE"
    ),
]
StartsOn = Annotated[
    date, Field(description="The first day it can happen. Today if the user says none.")
]

Result = Annotated[
    str,
    Field(
        min_length=1,
        description="A real result the user can check, not work to do. "
        "Example: Reach 1100 on Lichess",
    ),
]
DueOn = Annotated[
    date | None,
    Field(description="The day to reach it by, or null if the user gives none."),
]


def planning_tools(planner: Planner) -> list[Tool]:
    """The planning tools, connected to this planner."""

    @tool
    def list_goals() -> list[Goal]:
        """List the user's goals, with the id, domain and description of each."""
        return planner.list_goals()

    @tool
    def list_today() -> list[Task]:
        """List today's tasks. completed_at is empty when a task is not done yet.
        Unfinished tasks from earlier days are included."""
        return planner.list_today(date.today())

    @tool
    def list_open_tasks(goal_id: GoalId) -> list[Task]:
        """List all the unfinished tasks of one goal, on any day or without a day."""
        return [t for t in planner.list_by_goal(goal_id) if t.completed_at is None]

    @tool
    def create_task(
        goal_id: GoalId,
        description: Description,
        duration_minutes: Minutes,
        planned_for: PlannedFor,
    ) -> Task:
        """Save one new task. Call it once per task."""
        details = TaskDetails(goal_id, description, duration_minutes, planned_for)
        with _explain_mistakes():
            return planner.create_task(details)

    @tool
    def update_task(
        task_id: TaskId,
        goal_id: GoalId,
        description: Description,
        duration_minutes: Minutes,
        planned_for: PlannedFor,
    ) -> Task:
        """Change a task. Every value is replaced: repeat those that stay the same."""
        details = TaskDetails(goal_id, description, duration_minutes, planned_for)
        with _explain_mistakes():
            task = planner.update_task(task_id, details)
        if task is None:
            raise ToolError(f"There is no task with id {task_id}")
        return task

    @tool
    def delete_task(task_id: TaskId) -> str:
        """Delete a task for good."""
        with _explain_mistakes():
            deleted = planner.delete_task(task_id)
        if not deleted:
            raise ToolError(f"There is no task with id {task_id}")
        return "Deleted"

    @tool
    def list_routines(goal_id: GoalId) -> list[Routine]:
        """List the routines of one goal: the tasks that come back."""
        return planner.list_routines(goal_id)

    @tool
    def create_routine(
        goal_id: GoalId,
        description: Description,
        duration_minutes: Minutes,
        rrule: Rrule,
        starts_on: StartsOn,
    ) -> Routine:
        """Save one new routine. The app then creates its task on each day it happens,
        today included: do not create these tasks yourself."""
        details = RoutineDetails(
            goal_id, description, duration_minutes, rrule, starts_on
        )
        with _explain_mistakes():
            routine = planner.create_routine(details)
        planner.create_routine_tasks(date.today())
        return routine

    @tool
    def update_routine(
        routine_id: RoutineId,
        goal_id: GoalId,
        description: Description,
        duration_minutes: Minutes,
        rrule: Rrule,
        starts_on: StartsOn,
    ) -> Routine:
        """Change a routine and its unfinished task. Every value is replaced: repeat
        those that stay the same."""
        details = RoutineDetails(
            goal_id, description, duration_minutes, rrule, starts_on
        )
        with _explain_mistakes():
            routine = planner.update_routine(routine_id, details)
        if routine is None:
            raise ToolError(f"There is no routine with id {routine_id}")
        planner.create_routine_tasks(date.today())
        return routine

    @tool
    def delete_routine(routine_id: RoutineId) -> str:
        """Delete a routine and its unfinished task. What was done is kept."""
        if not planner.delete_routine(routine_id):
            raise ToolError(f"There is no routine with id {routine_id}")
        return "Deleted"

    @tool
    def list_milestones(goal_id: GoalId) -> list[Milestone]:
        """List the mini goals of one goal: real results on the way to it. reached_on
        is empty when it is not reached yet. Those not reached come last, the nearest
        day first."""
        return planner.list_milestones(goal_id)

    @tool
    def create_milestone(
        goal_id: GoalId, description: Result, due_on: DueOn
    ) -> Milestone:
        """Save one new mini goal. Only after the user agreed to it."""
        with _explain_mistakes():
            return planner.create_milestone(
                MilestoneDetails(goal_id, description, due_on)
            )

    return [
        list_goals,
        list_today,
        list_open_tasks,
        create_task,
        update_task,
        delete_task,
        list_routines,
        create_routine,
        update_routine,
        delete_routine,
        list_milestones,
        create_milestone,
    ]


@contextmanager
def _explain_mistakes() -> Iterator[None]:
    """Tell the model what it did wrong, so that it can correct it."""
    try:
        yield
    except UnknownGoalError as error:
        raise ToolError(f"{error}. Call list_goals to get the ids.") from error
    except RoutineTaskError as error:
        raise ToolError(str(error)) from error
