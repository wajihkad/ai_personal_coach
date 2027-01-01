from __future__ import annotations

# The data of the app, shared by the API, the agent and the storage.
# Plain dataclasses: no SQL and no JSON here.
from dataclasses import dataclass
from datetime import date, datetime


@dataclass
class GoalDetails:
    """What the user can write in a goal."""

    domain: str  # its name on screen, such as "Guitar"
    description: str


@dataclass
class Goal(GoalDetails):
    """A saved goal: its details, and what the app adds."""

    id: int
    tasks_left: int  # how many of its tasks are not done yet


@dataclass
class TaskDetails:
    """What the user or the coach can write in a task."""

    goal_id: int
    description: str
    duration_minutes: int
    planned_for: date | None  # when to do it, None = some day


@dataclass
class Task(TaskDetails):
    """A saved task: its details, and what the app adds."""

    id: int
    domain: str
    created_at: datetime
    completed_at: datetime | None  # when it was done, None = not done yet
    routine_id: int | None  # the routine it comes from, None = a single task


@dataclass
class RoutineDetails:
    """What the user or the coach can write in a routine."""

    goal_id: int
    description: str
    duration_minutes: int
    rrule: str  # when it happens, see recurrence.py
    starts_on: date


@dataclass
class Routine(RoutineDetails):
    """A saved routine. It creates one task each day it happens."""

    id: int
    created_at: datetime


@dataclass
class MilestoneDetails:
    """What the user can write in a milestone: a mini goal, on the way to a goal."""

    goal_id: int
    description: str  # a real result, such as "Reach 1100 on Lichess"
    due_on: date | None  # the day to reach it by, None = no day


@dataclass
class Milestone(MilestoneDetails):
    """A saved milestone. Only the user says when it is reached, never the tasks."""

    id: int
    reached_on: date | None  # None = not reached yet
