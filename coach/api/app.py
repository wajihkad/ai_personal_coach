from __future__ import annotations

# REST API used by the web app. Run with: uvicorn coach.api.app:app --reload
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Annotated

import openai
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from coach.chat.agent import Agent
from coach.chat.planning_tools import planning_tools
from coach.chat.prompts import CHAT_SYSTEM_PROMPT
from coach.config import settings
from coach.models import Goal, Task
from coach.storage.database import Database
from coach.storage.sqlite import SqliteDatabase

logger = logging.getLogger(__name__)


def get_database() -> Database:
    """The only place that chooses which database the app uses."""
    return SqliteDatabase(settings.data_dir / "coach.db")


# FastAPI calls get_database() and passes the result to the endpoint.
DatabaseDep = Annotated[Database, Depends(get_database)]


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


class TaskResponse(BaseModel):
    """The JSON sent to React. Same fields as `Task` in web/src/types.ts."""

    id: int
    domain: str
    description: str
    durationMinutes: int
    plannedFor: date | None
    completedAt: datetime | None


class TaskUpdate(BaseModel):
    done: bool


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)


class ChatReply(BaseModel):
    reply: str


def _to_response(task: Task) -> TaskResponse:
    return TaskResponse(
        id=task.id,
        domain=task.domain,
        description=task.description,
        durationMinutes=task.duration_minutes,
        plannedFor=task.planned_for,
        completedAt=task.completed_at,
    )


@app.get("/goals")
def get_goals(database: DatabaseDep) -> list[Goal]:
    return database.list_goals()


@app.get("/tasks/today")
def get_today(database: DatabaseDep) -> list[TaskResponse]:
    return [_to_response(task) for task in database.list_today(date.today())]


@app.patch("/tasks/{task_id}")
def update_task(
    task_id: int, update: TaskUpdate, database: DatabaseDep
) -> TaskResponse:
    task = database.set_completed(task_id, datetime.now() if update.done else None)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return _to_response(task)


@app.post("/chat")
def chat(request: ChatRequest, database: DatabaseDep, client: OpenAIDep) -> ChatReply:
    """Give the message to the agent. It may add tasks to today's plan."""
    agent = Agent(
        client, settings.chat_model, CHAT_SYSTEM_PROMPT, planning_tools(database)
    )
    try:
        return ChatReply(reply=agent.run(request.message))
    except openai.APIError as error:
        logger.exception("The OpenAI call failed")
        raise HTTPException(
            status_code=502, detail="The AI service did not answer"
        ) from error
