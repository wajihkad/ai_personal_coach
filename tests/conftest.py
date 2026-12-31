from __future__ import annotations

from datetime import date

from coach.models import Routine, RoutineDetails, TaskDetails
from coach.planning import Planner


def add_sample_tasks(planner: Planner) -> None:
    """Add one task for today to each sample goal (1 Chess, 2 Guitar, 3 Piano)."""
    today = date.today()
    planner.create_task(TaskDetails(1, "Play one slow game", 30, today))
    planner.create_task(TaskDetails(2, "Practise chord changes", 20, today))
    planner.create_task(TaskDetails(3, "Learn the first 8 bars", 30, today))


def add_routine(planner: Planner, rrule: str, starts_on: date) -> Routine:
    """Add a guitar routine."""
    return planner.create_routine(RoutineDetails(2, "Chords", 20, rrule, starts_on))
