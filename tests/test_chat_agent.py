from __future__ import annotations

import json
from datetime import date

import pytest

from coach.chat.agent import STOPPED_REPLY, Agent
from coach.chat.planning_tools import planning_tools
from coach.chat.tool import tool
from coach.models import MilestoneDetails, TaskDetails
from coach.planning import Planner
from coach.storage.sqlite import SqliteDatabase
from tests.conftest import add_routine
from tests.fake_openai import (
    FakeClient,
    calls_tools,
    create_task_call,
    replies,
    tool_call,
)


def run_chat(user_text: str, planner: Planner, client: FakeClient) -> str:
    agent = Agent(client, "fake-model", "Plan the day.", planning_tools(planner))
    return agent.run(user_text)


def tool_results(conversation: list) -> dict:
    """The tool results in a conversation, by call_id."""
    return {
        item["call_id"]: json.loads(item["output"])
        for item in conversation
        if isinstance(item, dict) and item.get("type") == "function_call_output"
    }


@pytest.fixture()
def planner(tmp_path) -> Planner:
    database = SqliteDatabase(tmp_path / "test.db")
    database.init()
    return Planner(database)


def test_plan_saves_tasks_and_returns_the_reply(planner):
    client = FakeClient(
        calls_tools(tool_call("a", "list_goals"), tool_call("b", "list_today")),
        calls_tools(
            create_task_call("c", 1, "Play one slow game", 25),
            create_task_call("d", 2, "Practise chord changes", 20),
        ),
        replies("25 min of chess, then 20 min of guitar."),
    )

    reply = run_chat("I have 45 min, chess and guitar please", planner, client)

    assert reply == "25 min of chess, then 20 min of guitar."
    today = [(a.domain, a.duration_minutes) for a in planner.list_today(date.today())]
    assert today == [("Chess", 25), ("Guitar", 20)]
    results = tool_results(client.inputs[-1])
    assert list(results) == ["a", "b", "c", "d"]  # every call got its result
    assert results["a"][0]["domain"] == "Chess"


def test_tool_call_comes_before_its_result(planner):
    call = tool_call("a", "list_goals")
    client = FakeClient(calls_tools(call), replies("Done."))

    run_chat("Hello", planner, client)

    user_message, sent_call, result = client.inputs[1]
    assert user_message == {"role": "user", "content": "Hello"}
    assert sent_call is call
    assert result["call_id"] == "a"


def test_model_can_correct_an_unknown_goal(planner):
    client = FakeClient(
        calls_tools(create_task_call("a", 999, "Play one slow game", 25)),
        calls_tools(create_task_call("b", 1, "Play one slow game", 25)),
        replies("Done."),
    )

    assert run_chat("25 min of chess", planner, client) == "Done."
    assert "999" in tool_results(client.inputs[1])["a"]["error"]
    assert len(planner.list_today(date.today())) == 1


@pytest.mark.parametrize(
    ("bad_call", "expected"),
    [
        (tool_call("a", "create_task", "{oops"), "Invalid JSON"),
        (
            tool_call("a", "create_task", '{"goal_id": 1}'),
            "description: Field required",
        ),
        (create_task_call("a", 1, "Play", 0), "duration_minutes"),
        (tool_call("a", "delete_everything"), "no tool named"),
    ],
)
def test_bad_tool_call_is_sent_back_as_an_error(planner, bad_call, expected):
    client = FakeClient(calls_tools(bad_call), replies("Sorry."))

    assert run_chat("Hello", planner, client) == "Sorry."
    assert expected in tool_results(client.inputs[1])["a"]["error"]
    assert planner.list_today(date.today()) == []


def test_agent_stops_when_the_model_never_does(planner):
    client = FakeClient(calls_tools(tool_call("a", "list_today")))

    assert run_chat("Hello", planner, client) == STOPPED_REPLY
    assert len(client.inputs) == 8


def test_model_can_change_and_delete_a_task(planner):
    planner.create_task(TaskDetails(1, "Play one slow game", 60, date.today()))
    planner.create_task(TaskDetails(1, "Solve 5 puzzles", 15, date.today()))
    change = {
        "task_id": 1,
        "goal_id": 1,
        "description": "Play one slow game",
        "duration_minutes": 30,
        "planned_for": None,
    }
    client = FakeClient(
        calls_tools(
            tool_call("a", "update_task", json.dumps(change)),
            tool_call("b", "delete_task", '{"task_id": 2}'),
            tool_call("c", "delete_task", '{"task_id": 999}'),
            tool_call("d", "list_open_tasks", '{"goal_id": 1}'),
        ),
        replies("Done."),
    )

    run_chat("30 min instead, some day, and no puzzles", planner, client)

    results = tool_results(client.inputs[1])
    assert results["b"] == "Deleted"
    assert "999" in results["c"]["error"]
    assert [(t["duration_minutes"], t["planned_for"]) for t in results["d"]] == [
        (30, None)
    ]


def test_model_is_told_that_a_routine_task_cannot_be_deleted(planner):
    add_routine(planner, "FREQ=DAILY", date.today())
    planner.create_routine_tasks(date.today())
    client = FakeClient(
        calls_tools(tool_call("a", "delete_task", '{"task_id": 1}')), replies("Sorry.")
    )

    assert run_chat("Remove the chords", planner, client) == "Sorry."
    assert "routine" in tool_results(client.inputs[1])["a"]["error"]


def test_model_can_create_change_and_delete_a_routine(planner):
    routine = {
        "goal_id": 2,
        "description": "Chords",
        "duration_minutes": 20,
        "rrule": "FREQ=DAILY",
        "starts_on": date.today().isoformat(),
    }
    shorter = routine | {"routine_id": 1, "duration_minutes": 10}
    wrong = routine | {"rrule": "every day"}
    client = FakeClient(
        calls_tools(
            tool_call("a", "create_routine", json.dumps(wrong)),
            tool_call("b", "create_routine", json.dumps(routine)),
            tool_call("c", "list_today"),
            tool_call("d", "update_routine", json.dumps(shorter)),
            tool_call("e", "list_today"),
            tool_call("f", "delete_routine", '{"routine_id": 1}'),
            tool_call("g", "list_routines", '{"goal_id": 2}'),
            tool_call("h", "delete_routine", '{"routine_id": 1}'),
        ),
        replies("Done."),
    )

    run_chat("20 min of chords every day", planner, client)

    results = tool_results(client.inputs[1])
    assert "rrule" in results["a"]["error"]
    assert [task["duration_minutes"] for task in results["c"]] == [20]
    assert [task["duration_minutes"] for task in results["e"]] == [10]
    assert (results["f"], results["g"]) == ("Deleted", [])
    assert "no routine" in results["h"]["error"]
    assert planner.list_today(date.today()) == []


def test_agent_works_with_any_tool():
    @tool
    def add(a: int, b: int) -> int:
        """Add two numbers."""
        return a + b

    client = FakeClient(
        calls_tools(tool_call("a", "add", '{"a": 2, "b": 3}')), replies("5")
    )

    assert Agent(client, "fake-model", "Count.", [add]).run("2 + 3?") == "5"
    assert tool_results(client.inputs[1]) == {"a": 5}


def test_a_bug_in_a_tool_is_not_hidden():
    @tool
    def broken() -> int:
        """Always fails."""
        return 1 // 0

    client = FakeClient(calls_tools(tool_call("a", "broken")), replies("Done."))

    with pytest.raises(ZeroDivisionError):
        Agent(client, "fake-model", "Try.", [broken]).run("Go")


def test_model_can_read_and_create_milestones(planner):
    reached = planner.create_milestone(MilestoneDetails(1, "Reach 1050", None))
    planner.set_reached(reached.id, date(2026, 12, 20))
    new = {"goal_id": 1, "description": "Reach 1100", "due_on": "2027-01-31"}
    client = FakeClient(
        calls_tools(
            tool_call("a", "create_milestone", json.dumps(new)),
            tool_call("b", "create_milestone", json.dumps(new | {"goal_id": 999})),
            tool_call("c", "list_milestones", '{"goal_id": 1}'),
        ),
        replies("Saved."),
    )

    run_chat("Yes, save it", planner, client)

    results = tool_results(client.inputs[1])
    assert "999" in results["b"]["error"]
    assert [(m["description"], m["reached_on"]) for m in results["c"]] == [
        ("Reach 1050", "2026-12-20"),
        ("Reach 1100", None),
    ]
