from __future__ import annotations

# Converts between the JSON of the API (schemas.py) and the data of the app (models.py).
from coach.api.schemas import (
    GoalRequest,
    GoalResponse,
    RoutineRequest,
    RoutineResponse,
    TaskRequest,
    TaskResponse,
)
from coach.models import Goal, GoalDetails, Routine, RoutineDetails, Task, TaskDetails


def to_goal_details(request: GoalRequest) -> GoalDetails:
    return GoalDetails(domain=request.domain, description=request.description)


def to_task_details(request: TaskRequest) -> TaskDetails:
    return TaskDetails(
        goal_id=request.goalId,
        description=request.description,
        duration_minutes=request.durationMinutes,
        planned_for=request.plannedFor,
    )


def to_routine_details(request: RoutineRequest) -> RoutineDetails:
    return RoutineDetails(
        goal_id=request.goalId,
        description=request.description,
        duration_minutes=request.durationMinutes,
        rrule=request.rrule,
        starts_on=request.startsOn,
    )


def to_goal_response(goal: Goal) -> GoalResponse:
    return GoalResponse(
        id=goal.id,
        domain=goal.domain,
        description=goal.description,
        tasksLeft=goal.tasks_left,
    )


def to_task_response(task: Task) -> TaskResponse:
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


def to_routine_response(routine: Routine) -> RoutineResponse:
    return RoutineResponse(
        id=routine.id,
        goalId=routine.goal_id,
        description=routine.description,
        durationMinutes=routine.duration_minutes,
        rrule=routine.rrule,
        startsOn=routine.starts_on,
    )
