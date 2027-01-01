from __future__ import annotations

# The JSON exchanged with React. Keep the fields the same as in web/src/types.ts.
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field, StringConstraints

from coach.recurrence import check_rrule

# A text that cannot be empty. The spaces around it are removed.
RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class GoalResponse(BaseModel):
    """Same fields as `Goal` in web/src/types.ts."""

    id: int
    domain: str
    description: str
    tasksLeft: int


class GoalRequest(BaseModel):
    """The JSON received from React. Same fields as `GoalDetails` in types.ts."""

    domain: RequiredText
    description: RequiredText


class TaskResponse(BaseModel):
    """The JSON sent to React. Same fields as `Task` in web/src/types.ts."""

    id: int
    goalId: int
    domain: str
    description: str
    durationMinutes: int
    plannedFor: date | None
    completedAt: datetime | None
    routineId: int | None


class TaskRequest(BaseModel):
    """The JSON received from React. Same fields as `TaskDetails` in types.ts."""

    goalId: int
    description: RequiredText
    durationMinutes: int = Field(ge=5)
    plannedFor: date | None


class TaskProgress(BaseModel):
    done: bool


class RoutineResponse(BaseModel):
    """Same fields as `Routine` in web/src/types.ts."""

    id: int
    goalId: int
    description: str
    durationMinutes: int
    rrule: str
    startsOn: date


class RoutineRequest(BaseModel):
    goalId: int
    description: RequiredText
    durationMinutes: int = Field(ge=5)
    rrule: Annotated[
        str,
        AfterValidator(check_rrule),  # a ValueError becomes a 422
        Field(examples=["FREQ=WEEKLY;BYDAY=MO,WE"]),
    ]
    startsOn: date


class MilestoneResponse(BaseModel):
    """Same fields as `Milestone` in web/src/types.ts."""

    id: int
    goalId: int
    description: str
    dueOn: date | None
    reachedOn: date | None


class MilestoneRequest(BaseModel):
    """Same fields as `MilestoneDetails` in types.ts."""

    goalId: int
    description: RequiredText
    dueOn: date | None


class MilestoneProgress(BaseModel):
    reached: bool


class ChatMessage(BaseModel):
    """Same fields as `ChatMessage` in web/src/types.ts."""

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    history: list[ChatMessage] = []  # the earlier messages, kept by React


class ChatReply(BaseModel):
    reply: str
