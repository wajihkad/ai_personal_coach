from __future__ import annotations

# REST API used by the web app. Run with: uvicorn coach.api.app:app --reload
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Annotated, Literal

import openai
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import AfterValidator, BaseModel, Field, StringConstraints

from coach.chat.agent import Agent
from coach.chat.planning_tools import planning_tools
from coach.chat.prompts import chat_instructions
from coach.config import settings
from coach.models import Routine, RoutineDetails, Task, TaskDetails
from coach.recurrence import check_rrule
from coach.storage.database import Database, RoutineTaskError, UnknownGoalError
from coach.storage.sqlite import SqliteDatabase

logger = logging.getLogger(__name__)

# The model reads the whole history each time: a longer one is slower and costs more.
MAX_HISTORY = 20


def get_database() -> Database:
    """The only place that chooses which database the app uses."""
    return SqliteDatabase(settings.data_dir / "coach.db")


def get_database_with_routines() -> Database:
    """The database, with today's routine tasks already created."""
    database = get_database()
    database.create_routine_tasks(date.today())
    return database


# FastAPI calls this function before each endpoint and passes it the result.
DatabaseDep = Annotated[Database, Depends(get_database_with_routines)]


def get_openai_client() -> openai.OpenAI:
    if not settings.openai_api_key:
        raise HTTPException(status_code=503, detail="OPENAI_API_KEY is not set")
    return openai.OpenAI(api_key=settings.openai_api_key, timeout=60)


OpenAIDep = Annotated[openai.OpenAI, Depends(get_openai_client)]


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # Runs once, when the API starts. The INFO logs show each tool call.
    logging.basicConfig(format="%(levelname)s %(name)s: %(message)s")
    logging.getLogger("coach").setLevel(logging.INFO)
    get_database().init()
    yield


app = FastAPI(title="AI Personal Coach", lifespan=lifespan)


class GoalResponse(BaseModel):
    """Same fields as `Goal` in web/src/types.ts."""

    id: int
    domain: str
    description: str
    tasksLeft: int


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
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    durationMinutes: int = Field(ge=5)
    plannedFor: date | None

    def to_details(self) -> TaskDetails:
        return TaskDetails(
            goal_id=self.goalId,
            description=self.description,
            duration_minutes=self.durationMinutes,
            planned_for=self.plannedFor,
        )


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
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    durationMinutes: int = Field(ge=5)
    rrule: Annotated[
        str,
        AfterValidator(check_rrule),  # a ValueError becomes a 422
        Field(examples=["FREQ=WEEKLY;BYDAY=MO,WE"]),
    ]
    startsOn: date

    def to_details(self) -> RoutineDetails:
        return RoutineDetails(
            goal_id=self.goalId,
            description=self.description,
            duration_minutes=self.durationMinutes,
            rrule=self.rrule,
            starts_on=self.startsOn,
        )


class ChatMessage(BaseModel):
    """Same fields as `ChatMessage` in web/src/types.ts."""

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    history: list[ChatMessage] = []  # the earlier messages, kept by React


class ChatReply(BaseModel):
    reply: str


def _to_response(task: Task) -> TaskResponse:
    return TaskResponse(
        id=task.id,
        goalId=task.goal_id,
        domain=task.domain,
        description=task.description,
        durationMinutes=task.duration_minutes,
        plannedFor=task.planned_for,
        completedAt=task.completed_at,
        routineId=task.routine_id,
    )


def _to_routine_response(routine: Routine) -> RoutineResponse:
    return RoutineResponse(
        id=routine.id,
        goalId=routine.goal_id,
        description=routine.description,
        durationMinutes=routine.duration_minutes,
        rrule=routine.rrule,
        startsOn=routine.starts_on,
    )


@app.exception_handler(UnknownGoalError)
def unknown_goal(_: Request, error: UnknownGoalError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(error)})


@app.exception_handler(RoutineTaskError)
def routine_task(_: Request, error: RoutineTaskError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(error)})


@app.get("/goals")
def get_goals(database: DatabaseDep) -> list[GoalResponse]:
    return [
        GoalResponse(
            id=goal.id,
            domain=goal.domain,
            description=goal.description,
            tasksLeft=goal.tasks_left,
        )
        for goal in database.list_goals()
    ]


@app.get("/goals/{goal_id}/tasks")
def get_goal_tasks(goal_id: int, database: DatabaseDep) -> list[TaskResponse]:
    return [_to_response(task) for task in database.list_by_goal(goal_id)]


@app.get("/tasks/today")
def get_today(database: DatabaseDep) -> list[TaskResponse]:
    return [_to_response(task) for task in database.list_today(date.today())]


@app.get("/tasks/completed")
def get_completed(
    database: DatabaseDep,
    first: Annotated[date, Query(alias="from")],
    last: Annotated[date, Query(alias="to")],
) -> list[TaskResponse]:
    """For example /tasks/completed?from=2026-12-01&to=2026-12-31."""
    return [_to_response(task) for task in database.list_completed(first, last)]


@app.post("/tasks", status_code=201)
def create_task(request: TaskRequest, database: DatabaseDep) -> TaskResponse:
    return _to_response(database.create_task(request.to_details()))


@app.put("/tasks/{task_id}")
def update_task(
    task_id: int, request: TaskRequest, database: DatabaseDep
) -> TaskResponse:
    task = database.update_task(task_id, request.to_details())
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return _to_response(task)


@app.patch("/tasks/{task_id}")
def set_progress(
    task_id: int, progress: TaskProgress, database: DatabaseDep
) -> TaskResponse:
    task = database.set_completed(task_id, datetime.now() if progress.done else None)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return _to_response(task)


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, database: DatabaseDep) -> None:
    if not database.delete_task(task_id):
        raise HTTPException(status_code=404, detail="Task not found")


@app.get("/goals/{goal_id}/routines")
def get_goal_routines(goal_id: int, database: DatabaseDep) -> list[RoutineResponse]:
    return [_to_routine_response(r) for r in database.list_routines(goal_id)]


@app.post("/routines", status_code=201)
def create_routine(request: RoutineRequest, database: DatabaseDep) -> RoutineResponse:
    return _to_routine_response(database.create_routine(request.to_details()))


@app.put("/routines/{routine_id}")
def update_routine(
    routine_id: int, request: RoutineRequest, database: DatabaseDep
) -> RoutineResponse:
    routine = database.update_routine(routine_id, request.to_details())
    if routine is None:
        raise HTTPException(status_code=404, detail="Routine not found")
    return _to_routine_response(routine)


@app.delete("/routines/{routine_id}", status_code=204)
def delete_routine(routine_id: int, database: DatabaseDep) -> None:
    if not database.delete_routine(routine_id):
        raise HTTPException(status_code=404, detail="Routine not found")


@app.post("/chat")
def chat(request: ChatRequest, database: DatabaseDep, client: OpenAIDep) -> ChatReply:
    """Give the message to the agent. It may add, change or delete tasks.
    The API does not keep the conversation: React sends it each time."""
    history = [message.model_dump() for message in request.history[-MAX_HISTORY:]]
    agent = Agent(
        client,
        settings.chat_model,
        chat_instructions(date.today()),
        planning_tools(database),
    )
    try:
        return ChatReply(reply=agent.run(request.message, history))
    except openai.APIError as error:
        logger.exception("The OpenAI call failed")
        raise HTTPException(
            status_code=502, detail="The AI service did not answer"
        ) from error
