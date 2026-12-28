from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from openai.types.responses import ResponseFunctionToolCall

from coach.chat.agent import STOPPED_REPLY, Agent
from coach.chat.planning_tools import planning_tools
from coach.chat.tool import tool
from coach.storage.sqlite import SqliteDatabase


class FakeClient:
    """Plays the model: gives the prepared responses one by one, and keeps what
    it received in `inputs`. The last response is repeated if the agent goes on."""

    def __init__(self, *responses: SimpleNamespace) -> None:
        self._responses = list(responses)
        self.inputs: list[list] = []
        self.responses = SimpleNamespace(create=self._create)

    def _create(self, *, input: list, **_) -> SimpleNamespace:
        self.inputs.append(list(input))  # a copy: the agent keeps adding to its list
        if len(self._responses) > 1:
            return self._responses.pop(0)
        return self._responses[0]


def tool_call(call_id: str, name: str, arguments: str = "{}"):
    return ResponseFunctionToolCall(
        type="function_call", call_id=call_id, name=name, arguments=arguments
    )


def create_action_call(call_id: str, goal_id: int, description: str, minutes: int):
    arguments = {
        "goal_id": goal_id,
        "description": description,
        "duration_minutes": minutes,
    }
    return tool_call(call_id, "create_action", json.dumps(arguments))


def calls_tools(*calls) -> SimpleNamespace:
    return SimpleNamespace(output=list(calls), output_text="")


def replies(text: str) -> SimpleNamespace:
    return SimpleNamespace(output=[], output_text=text)


def run_chat(user_text: str, database: SqliteDatabase, client: FakeClient) -> str:
    agent = Agent(client, "fake-model", "Plan the day.", planning_tools(database))
    return agent.run(user_text)


def tool_results(conversation: list) -> dict:
    """The tool results in a conversation, by call_id."""
    return {
        item["call_id"]: json.loads(item["output"])
        for item in conversation
        if isinstance(item, dict) and item.get("type") == "function_call_output"
    }


@pytest.fixture()
def database(tmp_path) -> SqliteDatabase:
    database = SqliteDatabase(tmp_path / "test.db")
    database.init()
    return database


def test_plan_saves_actions_and_returns_the_reply(database):
    client = FakeClient(
        calls_tools(tool_call("a", "list_goals"), tool_call("b", "list_today")),
        calls_tools(
            create_action_call("c", 1, "Play one slow game", 25),
            create_action_call("d", 2, "Practise chord changes", 20),
        ),
        replies("25 min of chess, then 20 min of guitar."),
    )

    reply = run_chat("I have 45 min, chess and guitar please", database, client)

    assert reply == "25 min of chess, then 20 min of guitar."
    today = [(a.domain, a.duration_minutes) for a in database.list_today()]
    assert today == [("Chess", 25), ("Guitar", 20)]
    results = tool_results(client.inputs[-1])
    assert list(results) == ["a", "b", "c", "d"]  # every call got its result
    assert results["a"][0]["domain"] == "Chess"


def test_tool_call_comes_before_its_result(database):
    call = tool_call("a", "list_goals")
    client = FakeClient(calls_tools(call), replies("Done."))

    run_chat("Hello", database, client)

    user_message, sent_call, result = client.inputs[1]
    assert user_message == {"role": "user", "content": "Hello"}
    assert sent_call is call
    assert result["call_id"] == "a"


def test_model_can_correct_an_unknown_goal(database):
    client = FakeClient(
        calls_tools(create_action_call("a", 999, "Play one slow game", 25)),
        calls_tools(create_action_call("b", 1, "Play one slow game", 25)),
        replies("Done."),
    )

    assert run_chat("25 min of chess", database, client) == "Done."
    assert "999" in tool_results(client.inputs[1])["a"]["error"]
    assert len(database.list_today()) == 1


@pytest.mark.parametrize(
    ("bad_call", "expected"),
    [
        (tool_call("a", "create_action", "{oops"), "Invalid JSON"),
        (
            tool_call("a", "create_action", '{"goal_id": 1}'),
            "description: Field required",
        ),
        (create_action_call("a", 1, "Play", 0), "duration_minutes"),
        (tool_call("a", "delete_everything"), "no tool named"),
    ],
)
def test_bad_tool_call_is_sent_back_as_an_error(database, bad_call, expected):
    client = FakeClient(calls_tools(bad_call), replies("Sorry."))

    assert run_chat("Hello", database, client) == "Sorry."
    assert expected in tool_results(client.inputs[1])["a"]["error"]
    assert database.list_today() == []


def test_agent_stops_when_the_model_never_does(database):
    client = FakeClient(calls_tools(tool_call("a", "list_today")))

    assert run_chat("Hello", database, client) == STOPPED_REPLY
    assert len(client.inputs) == 8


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
