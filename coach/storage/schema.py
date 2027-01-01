from __future__ import annotations

# The SQLite tables, and how the data of the older versions moves to them.
import sqlite3

_CREATE_GOALS = """
CREATE TABLE IF NOT EXISTS goals (
    id          INTEGER PRIMARY KEY,
    domain      TEXT    NOT NULL UNIQUE,
    description TEXT    NOT NULL
)
"""

_CREATE_TASKS = """
CREATE TABLE IF NOT EXISTS tasks (
    id               INTEGER PRIMARY KEY,
    goal_id          INTEGER NOT NULL REFERENCES goals(id),
    description      TEXT    NOT NULL,
    duration_minutes INTEGER NOT NULL,
    created_at       TEXT    NOT NULL,
    planned_for      TEXT,
    completed_at     TEXT
)
"""

# The routine, such as "guitar on Monday and Wednesday". Each time is its own task.
_CREATE_ROUTINES = """
CREATE TABLE IF NOT EXISTS routines (
    id               INTEGER PRIMARY KEY,
    goal_id          INTEGER NOT NULL REFERENCES goals(id),
    description      TEXT    NOT NULL,
    duration_minutes INTEGER NOT NULL,
    rrule            TEXT    NOT NULL, -- FREQ=WEEKLY;BYDAY=MO,WE
    starts_on        TEXT    NOT NULL,
    created_at       TEXT    NOT NULL
)
"""

# The mini goals of a goal: real results to reach.
_CREATE_MILESTONES = """
CREATE TABLE IF NOT EXISTS milestones (
    id          INTEGER PRIMARY KEY,
    goal_id     INTEGER NOT NULL REFERENCES goals(id),
    description TEXT    NOT NULL,
    due_on      TEXT, -- the day to reach it by, empty = no day
    reached_on  TEXT  -- empty = not reached yet
)
"""

# The routine a task comes from. Empty (NULL) for a single task.
_ADD_ROUTINE_ID = """
ALTER TABLE tasks ADD COLUMN routine_id INTEGER REFERENCES routines(id)
"""

_ONE_TASK_PER_ROUTINE_AND_DAY = """
CREATE UNIQUE INDEX IF NOT EXISTS one_task_per_routine_and_day
ON tasks (routine_id, planned_for)
WHERE routine_id IS NOT NULL
"""

# The first routines had weekdays, such as "0,2", in place of an RRULE.
_WEEKDAYS_TO_RRULE = """
UPDATE routines
SET starts_on = date(created_at),
    rrule = 'FREQ=WEEKLY;BYDAY=' ||
        replace(replace(replace(replace(replace(replace(replace(rrule,
        '0', 'MO'), '1', 'TU'), '2', 'WE'), '3', 'TH'), '4', 'FR'),
        '5', 'SA'), '6', 'SU')
"""

# Before 2026-12-28, tasks were "actions" that belonged to one day. We only know
# the day, so a finished action is completed on that day at midnight.
_COPY_ACTIONS_TO_TASKS = """
INSERT INTO tasks
    (id, goal_id, description, duration_minutes, created_at, planned_for, completed_at)
SELECT
    id, goal_id, description, duration_minutes, date || 'T00:00:00', date,
    CASE WHEN status = 'done' THEN date || 'T00:00:00' END
FROM actions
"""

_SAMPLE_GOALS = [
    ("Chess", "Reach 1200 on Lichess"),
    ("Guitar", "Play three songs from start to finish"),
    ("Piano", "Play a simple piece with both hands"),
]


def create_tables(connection: sqlite3.Connection) -> None:
    """Create what is missing, and add sample goals if there are none."""
    connection.execute(_CREATE_GOALS)
    count = connection.execute("SELECT COUNT(*) FROM goals").fetchone()[0]
    if count == 0:
        connection.executemany(
            "INSERT INTO goals (domain, description) VALUES (?, ?)",
            _SAMPLE_GOALS,
        )

    connection.execute(_CREATE_TASKS)
    if _table_exists(connection, "actions"):
        connection.execute(_COPY_ACTIONS_TO_TASKS)
        connection.execute("DROP TABLE actions")

    connection.execute(_CREATE_ROUTINES)
    if _column_exists(connection, "routines", "weekdays"):
        connection.execute("ALTER TABLE routines RENAME COLUMN weekdays TO rrule")
        connection.execute(
            "ALTER TABLE routines ADD COLUMN starts_on TEXT NOT NULL DEFAULT ''"
        )
        connection.execute(_WEEKDAYS_TO_RRULE)
    if not _column_exists(connection, "tasks", "routine_id"):
        connection.execute(_ADD_ROUTINE_ID)
    connection.execute(_ONE_TASK_PER_ROUTINE_AND_DAY)

    connection.execute(_CREATE_MILESTONES)


def _table_exists(connection: sqlite3.Connection, name: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
    ).fetchone()
    return row is not None


def _column_exists(connection: sqlite3.Connection, table: str, column: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM pragma_table_info(?) WHERE name = ?", (table, column)
    ).fetchone()
    return row is not None
