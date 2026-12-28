from __future__ import annotations

# The tools the coach uses to plan the day. The model reads the docstrings and
# the Field descriptions, so write them for the model.
from typing import Annotated

from pydantic import Field

from coach.chat.tool import Tool, ToolError, tool
from coach.models import Action, Goal
from coach.storage.database import Database, UnknownGoalError


def planning_tools(database: Database) -> list[Tool]:
    """The planning tools, connected to this database."""

    @tool
    def list_goals() -> list[Goal]:
        """List the user's goals, with the id, domain and description of each."""
        return database.list_goals()

    @tool
    def list_today() -> list[Action]:
        """List the actions already planned for today, with their status."""
        return database.list_today()

    @tool
    def create_action(
        goal_id: Annotated[
            int, Field(description="An id returned by list_goals. Never guess it.")
        ],
        description: Annotated[
            str, Field(description="A few words. Example: Play one slow game")
        ],
        duration_minutes: Annotated[int, Field(ge=5)],
    ) -> Action:
        """Save one new action in today's plan. Call it once per action."""
        try:
            return database.create_action(goal_id, description, duration_minutes)
        except UnknownGoalError as error:
            raise ToolError(f"{error}. Call list_goals to get the ids.") from error

    return [list_goals, list_today, create_action]
