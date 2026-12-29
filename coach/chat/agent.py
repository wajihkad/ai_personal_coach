from __future__ import annotations

# The agent loop. The model picks a tool, we run it and give back the result,
# again and again until the model replies to the user.
import json
import logging

import openai

from coach.chat.tool import Tool, ToolError

logger = logging.getLogger(__name__)

# Tools may already have saved things when we stop, so we do not say "it failed".
STOPPED_REPLY = "I had to stop before finishing. Some changes may already be saved."


class Agent:
    def __init__(
        self,
        client: openai.OpenAI,
        model: str,
        instructions: str,
        tools: list[Tool],
        max_turns: int = 8,
    ) -> None:
        self._client = client
        self._model = model
        self._instructions = instructions
        self._tools = {tool.name: tool for tool in tools}
        self._max_turns = max_turns

    def run(self, user_text: str, history: list[dict] | None = None) -> str:
        """Let the model use the tools, then return its reply to the user.
        history: the earlier messages, such as {"role": "user", "content": "Hi"}."""
        # The model remembers nothing between two calls: this list is its memory.
        conversation: list = [*(history or []), {"role": "user", "content": user_text}]

        for _ in range(self._max_turns):
            response = self._ask_model(conversation)
            calls = [item for item in response.output if item.type == "function_call"]
            if not calls:
                return response.output_text or STOPPED_REPLY

            # Keep everything the model produced: the API needs each tool call
            # (and the reasoning before it) to come before its result.
            conversation += response.output
            conversation += [self._answer(call) for call in calls]

        logger.warning("Agent stopped after %d turns", self._max_turns)
        return STOPPED_REPLY

    def _ask_model(self, conversation: list) -> openai.types.responses.Response:
        return self._client.responses.create(
            model=self._model,
            instructions=self._instructions,
            tools=[tool.schema() for tool in self._tools.values()],
            input=conversation,
        )

    def _answer(self, call: openai.types.responses.ResponseFunctionToolCall) -> dict:
        """Run the tool the model asked for, and wrap the result for the API."""
        result = self._run_tool(call.name, call.arguments)
        logger.info("Tool %s(%s) -> %s", call.name, call.arguments, result)
        return {
            "type": "function_call_output",
            "call_id": call.call_id,
            "output": result,
        }

    def _run_tool(self, name: str, arguments: str) -> str:
        """The model's mistakes become an "error" it can read. Real bugs still raise."""
        try:
            if name not in self._tools:
                raise ToolError(f"There is no tool named {name}")
            return self._tools[name].run(arguments)
        except ToolError as error:
            return json.dumps({"error": str(error)})
