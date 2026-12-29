from __future__ import annotations

# The tools the coach uses to manage the tasks. The model reads the docstrings and
# the Field descriptions, so write them for the model.
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from typing import Annotated

from pydantic import Field

from coach.chat.tool import Tool, ToolError, tool
from coach.models import Goal, Task, TaskDetails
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

    return [
        list_goals,
        list_today,
        list_open_tasks,
        create_task,
        update_task,
        delete_task,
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
