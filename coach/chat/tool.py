from __future__ import annotations

# @tool turns a Python function into a tool the model can call.
import inspect
from collections.abc import Callable
from dataclasses import dataclass
from typing import get_type_hints

from pydantic import BaseModel, ConfigDict, ValidationError, create_model
from pydantic_core import to_json


class ToolError(Exception):
    """Raised by a tool when the model made a mistake it can correct."""


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    arguments: type[BaseModel]  # describes the arguments, and checks them
    function: Callable[..., object]

    def schema(self) -> dict:
        """What the model sees of the tool, in the Responses API format."""
        return {
            "type": "function",
            "name": self.name,
            "description": self.description,
            # Pydantic leaves out "required" when there are no parameters.
            "parameters": {"required": [], **self.arguments.model_json_schema()},
            "strict": True,  # the model must follow the schema exactly
        }

    def run(self, arguments: str) -> str:
        """Check the JSON arguments, run the function, return its result as JSON."""
        try:
            checked = self.arguments.model_validate_json(arguments)
        except ValidationError as error:
            raise ToolError(_explain(error)) from error
        values = {name: getattr(checked, name) for name in self.arguments.model_fields}
        return to_json(self.function(**values)).decode()


def tool(function: Callable[..., object]) -> Tool:
    """Turn a function into a Tool. Its name, docstring and typed parameters
    become what the model sees."""
    name = function.__name__
    description = inspect.getdoc(function)
    if not description:
        raise TypeError(f"Tool {name} needs a docstring")
    return Tool(name, description, _arguments_model(function), function)


def _arguments_model(function: Callable[..., object]) -> type[BaseModel]:
    """Build a Pydantic model with one field per parameter of the function."""
    tool_name = function.__name__
    types = get_type_hints(function, include_extras=True)
    fields = {}
    for name, parameter in inspect.signature(function).parameters.items():
        if name not in types:
            raise TypeError(f"Tool {tool_name}: {name} needs a type")
        if parameter.default is not inspect.Parameter.empty:
            # In strict mode, the API wants every parameter to be required.
            raise TypeError(f"Tool {tool_name}: {name} cannot have a default")
        fields[name] = (types[name], ...)
    return create_model(tool_name, __config__=ConfigDict(extra="forbid"), **fields)


def _explain(error: ValidationError) -> str:
    """One short line per wrong argument, for the model."""
    lines = []
    for problem in error.errors(include_url=False):
        where = ".".join(str(part) for part in problem["loc"]) or "arguments"
        lines.append(f"{where}: {problem['msg']}")
    return "\n".join(lines)
