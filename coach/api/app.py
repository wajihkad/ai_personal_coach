from __future__ import annotations

# REST API used by the web app. Run with: uv run uvicorn coach.api.app:app --reload
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Annotated

import openai
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from coach.api.mappers import (
    to_goal_details,
    to_goal_response,
    to_milestone_details,
    to_milestone_response,
    to_routine_details,
    to_routine_response,
    to_task_details,
    to_task_response,
)
from coach.api.schemas import (
    ChatReply,
    ChatRequest,
    GoalRequest,
    GoalResponse,
    MilestoneProgress,
    MilestoneRequest,
    MilestoneResponse,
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
from coach.planning import Planner, RoutineTaskError
from coach.repositories import DuplicateGoalError, Storage, UnknownGoalError
from coach.storage.sqlite import SqliteDatabase

logger = logging.getLogger(__name__)

# The model reads the whole history each time: a longer one is slower and costs more.
MAX_HISTORY = 20


def get_storage() -> Storage:
    """The only place that chooses where the app keeps its data."""
    return SqliteDatabase(settings.data_dir / "coach.db")


def get_planner() -> Planner:
    """The planner, with today's routine tasks already created."""
    planner = Planner(get_storage())
    planner.create_routine_tasks(date.today())
    return planner


# FastAPI calls this function before each endpoint and passes it the result.
PlannerDep = Annotated[Planner, Depends(get_planner)]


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
    get_storage().init()
    yield


app = FastAPI(title="AI Personal Coach", lifespan=lifespan)


@app.exception_handler(UnknownGoalError)
def unknown_goal(_: Request, error: UnknownGoalError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(error)})


@app.exception_handler(DuplicateGoalError)
def duplicate_goal(_: Request, error: DuplicateGoalError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(error)})


@app.exception_handler(RoutineTaskError)
def routine_task(_: Request, error: RoutineTaskError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(error)})


@app.get("/goals")
def get_goals(planner: PlannerDep) -> list[GoalResponse]:
    return [to_goal_response(goal) for goal in planner.list_goals()]


@app.post("/goals", status_code=201)
def create_goal(request: GoalRequest, planner: PlannerDep) -> GoalResponse:
    return to_goal_response(planner.create_goal(to_goal_details(request)))


@app.put("/goals/{goal_id}")
def update_goal(
    goal_id: int, request: GoalRequest, planner: PlannerDep
) -> GoalResponse:
    goal = planner.update_goal(goal_id, to_goal_details(request))
    if goal is None:
        raise HTTPException(status_code=404, detail="Goal not found")
    return to_goal_response(goal)


@app.delete("/goals/{goal_id}", status_code=204)
def delete_goal(goal_id: int, planner: PlannerDep) -> None:
    if not planner.delete_goal(goal_id):
        raise HTTPException(status_code=404, detail="Goal not found")


@app.get("/goals/{goal_id}/tasks")
def get_goal_tasks(goal_id: int, planner: PlannerDep) -> list[TaskResponse]:
    return [to_task_response(task) for task in planner.list_by_goal(goal_id)]


@app.get("/tasks/today")
def get_today(planner: PlannerDep) -> list[TaskResponse]:
    return [to_task_response(task) for task in planner.list_today(date.today())]


@app.get("/tasks/completed")
def get_completed(
    planner: PlannerDep,
    first: Annotated[date, Query(alias="from")],
    last: Annotated[date, Query(alias="to")],
) -> list[TaskResponse]:
    """For example /tasks/completed?from=2026-12-01&to=2026-12-31."""
    return [to_task_response(task) for task in planner.list_completed(first, last)]


@app.post("/tasks", status_code=201)
def create_task(request: TaskRequest, planner: PlannerDep) -> TaskResponse:
    return to_task_response(planner.create_task(to_task_details(request)))


@app.put("/tasks/{task_id}")
def update_task(
    task_id: int, request: TaskRequest, planner: PlannerDep
) -> TaskResponse:
    task = planner.update_task(task_id, to_task_details(request))
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return to_task_response(task)


@app.patch("/tasks/{task_id}")
def set_progress(
    task_id: int, progress: TaskProgress, planner: PlannerDep
) -> TaskResponse:
    task = planner.set_completed(task_id, datetime.now() if progress.done else None)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return to_task_response(task)


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, planner: PlannerDep) -> None:
    if not planner.delete_task(task_id):
        raise HTTPException(status_code=404, detail="Task not found")


@app.get("/goals/{goal_id}/routines")
def get_goal_routines(goal_id: int, planner: PlannerDep) -> list[RoutineResponse]:
    return [to_routine_response(r) for r in planner.list_routines(goal_id)]


@app.post("/routines", status_code=201)
def create_routine(request: RoutineRequest, planner: PlannerDep) -> RoutineResponse:
    return to_routine_response(planner.create_routine(to_routine_details(request)))


@app.put("/routines/{routine_id}")
def update_routine(
    routine_id: int, request: RoutineRequest, planner: PlannerDep
) -> RoutineResponse:
    routine = planner.update_routine(routine_id, to_routine_details(request))
    if routine is None:
        raise HTTPException(status_code=404, detail="Routine not found")
    return to_routine_response(routine)


@app.delete("/routines/{routine_id}", status_code=204)
def delete_routine(routine_id: int, planner: PlannerDep) -> None:
    if not planner.delete_routine(routine_id):
        raise HTTPException(status_code=404, detail="Routine not found")


@app.get("/goals/{goal_id}/milestones")
def get_goal_milestones(goal_id: int, planner: PlannerDep) -> list[MilestoneResponse]:
    return [to_milestone_response(m) for m in planner.list_milestones(goal_id)]


@app.post("/milestones", status_code=201)
def create_milestone(
    request: MilestoneRequest, planner: PlannerDep
) -> MilestoneResponse:
    return to_milestone_response(
        planner.create_milestone(to_milestone_details(request))
    )


@app.put("/milestones/{milestone_id}")
def update_milestone(
    milestone_id: int, request: MilestoneRequest, planner: PlannerDep
) -> MilestoneResponse:
    milestone = planner.update_milestone(milestone_id, to_milestone_details(request))
    if milestone is None:
        raise HTTPException(status_code=404, detail="Milestone not found")
    return to_milestone_response(milestone)


@app.patch("/milestones/{milestone_id}")
def set_reached(
    milestone_id: int, progress: MilestoneProgress, planner: PlannerDep
) -> MilestoneResponse:
    reached_on = date.today() if progress.reached else None
    milestone = planner.set_reached(milestone_id, reached_on)
    if milestone is None:
        raise HTTPException(status_code=404, detail="Milestone not found")
    return to_milestone_response(milestone)


@app.delete("/milestones/{milestone_id}", status_code=204)
def delete_milestone(milestone_id: int, planner: PlannerDep) -> None:
    if not planner.delete_milestone(milestone_id):
        raise HTTPException(status_code=404, detail="Milestone not found")


@app.post("/chat")
def chat(request: ChatRequest, planner: PlannerDep, client: OpenAIDep) -> ChatReply:
    """Give the message to the agent. It may add, change or delete tasks.
    The API does not keep the conversation: React sends it each time."""
    history = [message.model_dump() for message in request.history[-MAX_HISTORY:]]
    agent = Agent(
        client,
        settings.chat_model,
        chat_instructions(date.today()),
        planning_tools(planner),
    )
    try:
        return ChatReply(reply=agent.run(request.message, history))
    except openai.APIError as error:
        logger.exception("The OpenAI call failed")
        raise HTTPException(
            status_code=502, detail="The AI service did not answer"
        ) from error
