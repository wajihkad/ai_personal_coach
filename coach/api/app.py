from __future__ import annotations

# REST API used by the web app. Run with: uvicorn coach.api.app:app --reload
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Annotated

import openai
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from coach.api.mappers import (
    to_goal_response,
    to_routine_details,
    to_routine_response,
    to_task_details,
    to_task_response,
)
from coach.api.schemas import (
    ChatReply,
    ChatRequest,
    GoalResponse,
    RoutineRequest,
    RoutineResponse,
    TaskProgress,
    TaskRequest,
    TaskResponse,
)
from coach.chat.agent import Agent
from coach.chat.planning_tools import planning_tools
from coach.chat.prompts import chat_instructions
from coach.config import settings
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


@app.exception_handler(UnknownGoalError)
def unknown_goal(_: Request, error: UnknownGoalError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(error)})


@app.exception_handler(RoutineTaskError)
def routine_task(_: Request, error: RoutineTaskError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(error)})


@app.get("/goals")
def get_goals(database: DatabaseDep) -> list[GoalResponse]:
    return [to_goal_response(goal) for goal in database.list_goals()]


@app.get("/goals/{goal_id}/tasks")
def get_goal_tasks(goal_id: int, database: DatabaseDep) -> list[TaskResponse]:
    return [to_task_response(task) for task in database.list_by_goal(goal_id)]


@app.get("/tasks/today")
def get_today(database: DatabaseDep) -> list[TaskResponse]:
    return [to_task_response(task) for task in database.list_today(date.today())]


@app.get("/tasks/completed")
def get_completed(
    database: DatabaseDep,
    first: Annotated[date, Query(alias="from")],
    last: Annotated[date, Query(alias="to")],
) -> list[TaskResponse]:
    """For example /tasks/completed?from=2026-12-01&to=2026-12-31."""
    return [to_task_response(task) for task in database.list_completed(first, last)]


@app.post("/tasks", status_code=201)
def create_task(request: TaskRequest, database: DatabaseDep) -> TaskResponse:
    return to_task_response(database.create_task(to_task_details(request)))


@app.put("/tasks/{task_id}")
def update_task(
    task_id: int, request: TaskRequest, database: DatabaseDep
) -> TaskResponse:
    task = database.update_task(task_id, to_task_details(request))
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return to_task_response(task)


@app.patch("/tasks/{task_id}")
def set_progress(
    task_id: int, progress: TaskProgress, database: DatabaseDep
) -> TaskResponse:
    task = database.set_completed(task_id, datetime.now() if progress.done else None)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return to_task_response(task)


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, database: DatabaseDep) -> None:
    if not database.delete_task(task_id):
        raise HTTPException(status_code=404, detail="Task not found")


@app.get("/goals/{goal_id}/routines")
def get_goal_routines(goal_id: int, database: DatabaseDep) -> list[RoutineResponse]:
    return [to_routine_response(r) for r in database.list_routines(goal_id)]


@app.post("/routines", status_code=201)
def create_routine(request: RoutineRequest, database: DatabaseDep) -> RoutineResponse:
    return to_routine_response(database.create_routine(to_routine_details(request)))


@app.put("/routines/{routine_id}")
def update_routine(
    routine_id: int, request: RoutineRequest, database: DatabaseDep
) -> RoutineResponse:
    routine = database.update_routine(routine_id, to_routine_details(request))
    if routine is None:
        raise HTTPException(status_code=404, detail="Routine not found")
    return to_routine_response(routine)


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
