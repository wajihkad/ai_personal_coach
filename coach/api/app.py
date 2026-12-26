from __future__ import annotations

# REST API used by the web app. Run with: uvicorn coach.api.app:app --reload
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from coach.models import Action, Status
from coach.storage import actions
from coach.storage.db import init_db


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()  # runs once, when the API starts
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


def _to_response(action: Action) -> ActionResponse:
    return ActionResponse(
        id=action.id,
        domain=action.domain,
        description=action.description,
        durationMinutes=action.duration_minutes,
        status=action.status.value,
    )


@app.get("/today")
def get_today() -> list[ActionResponse]:
    return [_to_response(action) for action in actions.list_today()]


@app.patch("/actions/{action_id}")
def update_action(action_id: int, update: StatusUpdate) -> ActionResponse:
    action = actions.set_status(action_id, Status(update.status))
    if action is None:
        raise HTTPException(status_code=404, detail="Action not found")
    return _to_response(action)
