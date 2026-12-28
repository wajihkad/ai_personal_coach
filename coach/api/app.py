from __future__ import annotations

# REST API used by the web app. Run with: uvicorn coach.api.app:app --reload
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal

import openai
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from coach.chat.agent import Agent
from coach.chat.planning_tools import planning_tools
from coach.chat.prompts import CHAT_SYSTEM_PROMPT
from coach.config import settings
from coach.models import Action, Status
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


class ActionResponse(BaseModel):
    """The JSON sent to React. Same fields as `Action` in web/src/types.ts."""

    id: int
    domain: str
    description: str
    durationMinutes: int
    status: str


class StatusUpdate(BaseModel):
    status: Literal["pending", "done"]


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)


class ChatReply(BaseModel):
    reply: str


def _to_response(action: Action) -> ActionResponse:
    return ActionResponse(
        id=action.id,
        domain=action.domain,
        description=action.description,
        durationMinutes=action.duration_minutes,
        status=action.status.value,
    )


@app.get("/today")
def get_today(database: DatabaseDep) -> list[ActionResponse]:
    return [_to_response(action) for action in database.list_today()]


@app.patch("/actions/{action_id}")
def update_action(
    action_id: int, update: StatusUpdate, database: DatabaseDep
) -> ActionResponse:
    action = database.set_status(action_id, Status(update.status))
    if action is None:
        raise HTTPException(status_code=404, detail="Action not found")
    return _to_response(action)


@app.post("/chat")
def chat(request: ChatRequest, database: DatabaseDep, client: OpenAIDep) -> ChatReply:
    """Give the message to the agent. It may add actions to today's plan."""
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
