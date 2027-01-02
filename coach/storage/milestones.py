from __future__ import annotations

# The SQL of the milestones.
import sqlite3
from datetime import date

from coach.models import Milestone, MilestoneDetails
from coach.storage.goals import check_goal
from coach.storage.mappers import day_to_text, to_milestone


class SqliteMilestones:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def list_by_goal(self, goal_id: int) -> list[Milestone]:
        # "reached_on IS NULL" is 0 or 1: what is reached goes first. In the same way,
        # the milestones without a date go last.
        rows = self._connection.execute(
            """
            SELECT * FROM milestones
            WHERE goal_id = ?
            ORDER BY reached_on IS NULL, reached_on, due_on IS NULL, due_on, id
            """,
            (goal_id,),
        ).fetchall()
        return [to_milestone(row) for row in rows]

    def create(self, details: MilestoneDetails) -> Milestone:
        with check_goal(details.goal_id):
            cursor = self._connection.execute(
                """
                INSERT INTO milestones (goal_id, description, due_on)
                VALUES (?, ?, ?)
                """,
                (details.goal_id, details.description, day_to_text(details.due_on)),
            )
        return self._find(cursor.lastrowid)

    def update(self, milestone_id: int, details: MilestoneDetails) -> Milestone | None:
        with check_goal(details.goal_id):
            self._connection.execute(
                """
                UPDATE milestones
                SET goal_id = ?, description = ?, due_on = ?
                WHERE id = ?
                """,
                (
                    details.goal_id,
                    details.description,
                    day_to_text(details.due_on),
                    milestone_id,
                ),
            )
        return self._find(milestone_id)

    def set_reached(
        self, milestone_id: int, reached_on: date | None
    ) -> Milestone | None:
        self._connection.execute(
            "UPDATE milestones SET reached_on = ? WHERE id = ?",
            (day_to_text(reached_on), milestone_id),
        )
        return self._find(milestone_id)

    def delete(self, milestone_id: int) -> bool:
        cursor = self._connection.execute(
            "DELETE FROM milestones WHERE id = ?", (milestone_id,)
        )
        return cursor.rowcount > 0

    def delete_by_goal(self, goal_id: int) -> None:
        self._connection.execute("DELETE FROM milestones WHERE goal_id = ?", (goal_id,))

    def _find(self, milestone_id: int) -> Milestone | None:
        row = self._connection.execute(
            "SELECT * FROM milestones WHERE id = ?", (milestone_id,)
        ).fetchone()
        return to_milestone(row) if row else None
