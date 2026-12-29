from __future__ import annotations

# The tools the coach uses to manage the tasks and the routines. The model reads the
# docstrings and the Field descriptions, so write them for the model.
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from typing import Annotated

from pydantic import AfterValidator, Field

from coach.chat.tool import Tool, ToolError, tool
from coach.models import Goal, Routine, RoutineDetails, Task, TaskDetails
from coach.recurrence import check_rrule
from coach.storage.database import Database, RoutineTaskError, UnknownGoalError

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


def planning_tools(database: Database) -> list[Tool]:
    """The planning tools, connected to this database."""

    @tool
    def list_goals() -> list[Goal]:
        """List the user's goals, with the id, domain and description of each."""
        return database.list_goals()

    @tool
    def list_today() -> list[Task]:
        """List today's tasks. completed_at is empty when a task is not done yet.
        Unfinished tasks from earlier days are included."""
        return database.list_today(date.today())

    @tool
    def list_open_tasks(goal_id: GoalId) -> list[Task]:
        """List all the unfinished tasks of one goal, on any day or without a day."""
        return [t for t in database.list_by_goal(goal_id) if t.completed_at is None]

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
            return database.create_task(details)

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
            task = database.update_task(task_id, details)
        if task is None:
            raise ToolError(f"There is no task with id {task_id}")
        return task

    @tool
    def delete_task(task_id: TaskId) -> str:
        """Delete a task for good."""
        with _explain_mistakes():
            deleted = database.delete_task(task_id)
        if not deleted:
            raise ToolError(f"There is no task with id {task_id}")
        return "Deleted"

    @tool
    def list_routines(goal_id: GoalId) -> list[Routine]:
        """List the routines of one goal: the tasks that come back."""
        return database.list_routines(goal_id)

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
            routine = database.create_routine(details)
        database.create_routine_tasks(date.today())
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
            routine = database.update_routine(routine_id, details)
        if routine is None:
            raise ToolError(f"There is no routine with id {routine_id}")
        database.create_routine_tasks(date.today())
        return routine

    @tool
    def delete_routine(routine_id: RoutineId) -> str:
        """Delete a routine and its unfinished task. What was done is kept."""
        if not database.delete_routine(routine_id):
            raise ToolError(f"There is no routine with id {routine_id}")
        return "Deleted"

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
