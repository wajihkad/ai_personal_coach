from __future__ import annotations

# A fake OpenAI client for the tests: no network, no API key.
import json
from datetime import date
from types import SimpleNamespace

from openai.types.responses import ResponseFunctionToolCall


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


def create_task_call(call_id: str, goal_id: int, description: str, minutes: int):
    arguments = {
        "goal_id": goal_id,
        "description": description,
        "duration_minutes": minutes,
        "planned_for": date.today().isoformat(),
    }
    return tool_call(call_id, "create_task", json.dumps(arguments))


def calls_tools(*calls) -> SimpleNamespace:
    return SimpleNamespace(output=list(calls), output_text="")


def replies(text: str) -> SimpleNamespace:
    return SimpleNamespace(output=[], output_text=text)
