from __future__ import annotations

import pytest

from coach.chat.planning_tools import planning_tools
from coach.chat.tool import tool
from coach.storage.sqlite import SqliteDatabase


def test_tool_builds_the_schema_from_the_function(tmp_path):
    list_goals, _, create_action = planning_tools(SqliteDatabase(tmp_path / "test.db"))
    assert list_goals.schema()["parameters"]["required"] == []

    schema = create_action.schema()

    assert schema["name"] == "create_action"
    assert schema["description"].startswith("Save one new action")
    parameters = schema["parameters"]
    assert parameters["required"] == ["goal_id", "description", "duration_minutes"]
    assert parameters["additionalProperties"] is False
    assert parameters["properties"]["duration_minutes"]["minimum"] == 5


def test_tool_rejects_a_function_the_model_could_not_use():
    def no_docstring() -> None: ...

    def no_type(a) -> None:
        """Do something."""

    def with_default(a: int = 1) -> None:
        """Do something."""

    for function in (no_docstring, no_type, with_default):
        with pytest.raises(TypeError, match=function.__name__):
            tool(function)
