from __future__ import annotations

# The tools the coach uses to plan the day. The model reads the docstrings and
# the Field descriptions, so write them for the model.
from datetime import date
from typing import Annotated

from pydantic import Field

from coach.chat.tool import Tool, ToolError, tool
from coach.models import Goal, Task
from coach.storage.database import Database, UnknownGoalError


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
    def create_task(
        goal_id: Annotated[
            int, Field(description="An id returned by list_goals. Never guess it.")
        ],
        description: Annotated[
            str, Field(description="A few words. Example: Play one slow game")
        ],
        duration_minutes: Annotated[int, Field(ge=5)],
    ) -> Task:
        """Save one new task in today's plan. Call it once per task."""
        try:
            return database.create_task(
                goal_id, description, duration_minutes, planned_for=date.today()
            )
        except UnknownGoalError as error:
            raise ToolError(f"{error}. Call list_goals to get the ids.") from error

    return [list_goals, list_today, create_task]
