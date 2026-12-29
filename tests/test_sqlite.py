from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

import pytest

from coach.models import TaskDetails
from coach.storage.database import RoutineTaskError, UnknownGoalError
from coach.storage.sqlite import SqliteDatabase
from tests.conftest import add_routine, add_sample_tasks

TODAY = date(2026, 12, 28)
YESTERDAY = TODAY - timedelta(days=1)
TOMORROW = TODAY + timedelta(days=1)
MONDAY_AND_WEDNESDAY = "FREQ=WEEKLY;BYDAY=MO,WE"


@pytest.fixture()
def database(tmp_path) -> SqliteDatabase:
    database = SqliteDatabase(tmp_path / "test.db")
    database.init()
    return database


def descriptions(tasks) -> list[str]:
    return [task.description for task in tasks]


def test_new_database_has_goals_but_no_tasks(database):
    goals = database.list_goals()
    assert [goal.domain for goal in goals] == ["Chess", "Guitar", "Piano"]
    assert database.list_today(TODAY) == []


def test_create_task(database):
    created = database.create_task(TaskDetails(2, "Practise chord changes", 20, TODAY))
    assert created.domain == "Guitar"  # read from the goal
    assert created.planned_for == TODAY
    assert created.completed_at is None
    assert database.list_today(TODAY) == [created]


def test_create_task_with_unknown_goal_is_rejected(database):
    with pytest.raises(UnknownGoalError, match="999"):
        database.create_task(TaskDetails(999, "Play", 30, TODAY))
    assert database.list_today(TODAY) == []


def test_today_keeps_what_was_not_done_before(database):
    database.create_task(TaskDetails(1, "Today", 10, TODAY))
    database.create_task(TaskDetails(1, "Yesterday", 10, YESTERDAY))
    database.create_task(TaskDetails(1, "Tomorrow", 10, TOMORROW))
    database.create_task(TaskDetails(1, "Some day", 10, None))
    assert descriptions(database.list_today(TODAY)) == ["Yesterday", "Today"]


def test_today_shows_what_was_done_today_only(database):
    old = database.create_task(TaskDetails(1, "Done yesterday", 10, YESTERDAY))
    late = database.create_task(TaskDetails(1, "Late, done today", 10, YESTERDAY))
    early = database.create_task(TaskDetails(1, "Early, done today", 10, TOMORROW))
    database.set_completed(old.id, datetime(2026, 12, 27, 23, 59))
    database.set_completed(late.id, datetime(2026, 12, 28, 0, 0))
    database.set_completed(early.id, datetime(2026, 12, 28, 23, 59))
    assert descriptions(database.list_today(TODAY)) == [
        "Late, done today",
        "Early, done today",
    ]


def test_list_completed_includes_both_days(database):
    for day in (26, 27, 28):
        task = database.create_task(TaskDetails(1, f"Done on {day}", 10, None))
        database.set_completed(task.id, datetime(2026, 12, day, 23, 59))
    database.create_task(TaskDetails(1, "Not done", 10, YESTERDAY))

    done = database.list_completed(YESTERDAY, TODAY)

    assert descriptions(done) == ["Done on 28", "Done on 27"]


def test_list_by_goal_puts_the_tasks_without_a_date_last(database):
    database.create_task(TaskDetails(1, "Some day", 10, None))
    database.create_task(TaskDetails(1, "Tomorrow", 10, TOMORROW))
    database.create_task(TaskDetails(2, "Another goal", 10, TODAY))
    assert descriptions(database.list_by_goal(1)) == ["Tomorrow", "Some day"]


def test_list_by_goal_gives_the_last_done_first(database):
    for day in (26, 28, 27):
        task = database.create_task(TaskDetails(1, f"Done on {day}", 10, None))
        database.set_completed(task.id, datetime(2026, 12, day, 9, 0))
    assert descriptions(database.list_by_goal(1)) == [
        "Done on 28",
        "Done on 27",
        "Done on 26",
    ]


def test_goals_count_only_the_tasks_left(database):
    add_sample_tasks(database)
    database.create_task(TaskDetails(1, "Another one", 10, None))
    database.set_completed(3, datetime.now())
    assert [goal.tasks_left for goal in database.list_goals()] == [2, 1, 0]


def test_update_task_keeps_its_progress(database):
    task = database.create_task(TaskDetails(1, "Play", 30, TODAY))
    database.set_completed(task.id, datetime(2026, 12, 28, 10, 0))
    updated = database.update_task(task.id, TaskDetails(2, "Practise", 15, None))
    assert (updated.domain, updated.description) == ("Guitar", "Practise")
    assert (updated.duration_minutes, updated.planned_for) == (15, None)
    assert updated.completed_at == datetime(2026, 12, 28, 10, 0)


def test_update_task_with_unknown_ids(database):
    task = database.create_task(TaskDetails(1, "Play", 30, TODAY))
    assert database.update_task(999, TaskDetails(1, "Play", 30, TODAY)) is None
    with pytest.raises(UnknownGoalError, match="999"):
        database.update_task(task.id, TaskDetails(999, "Play", 30, TODAY))


def test_delete_task(database):
    task = database.create_task(TaskDetails(1, "Play", 30, TODAY))
    assert database.delete_task(task.id) is True
    assert database.delete_task(task.id) is False
    assert database.list_today(TODAY) == []


def test_set_completed_changes_only_one_task(database):
    add_sample_tasks(database)
    now = datetime.now().replace(microsecond=0)
    assert database.set_completed(2, now).completed_at == now
    today = database.list_today(date.today())
    assert [task.completed_at for task in today] == [None, now, None]
    assert database.set_completed(2, None).completed_at is None


def test_set_completed_unknown_id_returns_none(database):
    assert database.set_completed(999, datetime.now()) is None


def test_init_twice_keeps_the_data(database):
    add_sample_tasks(database)
    database.init()
    assert len(database.list_today(date.today())) == 3


def test_old_actions_become_tasks(database):
    with database.connect() as connection:
        connection.execute(
            "CREATE TABLE actions (id INTEGER PRIMARY KEY, date TEXT, goal_id INTEGER,"
            " description TEXT, duration_minutes INTEGER, status TEXT)"
        )
        connection.execute(
            "INSERT INTO actions VALUES (4, '2026-12-27', 1, 'Late', 10, 'pending'),"
            " (7, '2026-12-27', 2, 'Done', 20, 'done')"
        )

    database.init()
    database.init()  # the second time, there is nothing left to copy

    assert [task.id for task in database.list_today(TODAY)] == [4]
    done = [t for t in database.list_today(YESTERDAY) if t.completed_at]
    assert descriptions(done) == ["Done"]


def add_routine_task(database, routine_id: int | None, day: str) -> None:
    with database.connect() as connection:
        connection.execute(
            "INSERT INTO tasks (goal_id, description, duration_minutes, created_at,"
            " planned_for, routine_id) VALUES (2, 'Chords', 20, ?, ?, ?)",
            (f"{day}T08:00:00", day, routine_id),
        )


def test_a_routine_has_only_one_task_per_day(database):
    add_routine(database, MONDAY_AND_WEDNESDAY, TODAY)
    add_routine_task(database, 1, "2026-12-28")
    add_routine_task(database, 1, "2026-12-30")  # another day is fine
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        add_routine_task(database, 1, "2026-12-28")


def test_single_tasks_can_be_the_same_on_one_day(database):
    add_routine_task(database, None, "2026-12-28")
    add_routine_task(database, None, "2026-12-28")
    assert descriptions(database.list_today(TODAY)) == ["Chords", "Chords"]


def test_tasks_from_before_routines_are_kept(database):
    task = database.create_task(TaskDetails(1, "Play", 30, TODAY))
    with database.connect() as connection:  # go back to the old tables
        connection.execute("DROP INDEX one_task_per_routine_and_day")
        connection.execute("ALTER TABLE tasks DROP COLUMN routine_id")
        connection.execute("DROP TABLE routines")

    database.init()
    database.init()  # the second time, the column is already there

    assert database.list_today(TODAY) == [task]


def test_routine_tasks_are_created_on_the_right_days(database):
    add_routine(database, MONDAY_AND_WEDNESDAY, TODAY)  # TODAY is a Monday
    created_on = []
    for days in range(7):
        day = TODAY + timedelta(days=days)
        database.create_routine_tasks(day)
        if day in [task.planned_for for task in database.list_today(day)]:
            created_on.append(day)
    assert created_on == [date(2026, 12, 28), date(2026, 12, 30)]


def test_routine_task_is_created_once_and_stays_done(database):
    add_routine(database, "FREQ=DAILY", TODAY)
    database.create_routine_tasks(TODAY)
    [task] = database.list_today(TODAY)
    database.set_completed(task.id, datetime(2026, 12, 28, 9, 0))

    database.create_routine_tasks(TODAY)

    [same_task] = database.list_today(TODAY)
    assert same_task.id == task.id
    assert same_task.completed_at is not None


def test_missed_routine_task_stays_until_the_next_one(database):
    add_routine(database, MONDAY_AND_WEDNESDAY, TODAY)
    shown = []
    for days in range(3):  # Monday, Tuesday, Wednesday
        day = TODAY + timedelta(days=days)
        database.create_routine_tasks(day)
        shown.append([task.planned_for.day for task in database.list_today(day)])
    assert shown == [[28], [28], [30]]


def test_done_routine_tasks_and_single_tasks_are_never_replaced(database):
    add_routine(database, MONDAY_AND_WEDNESDAY, TODAY)
    database.create_routine_tasks(TODAY)
    [monday] = database.list_today(TODAY)
    database.set_completed(monday.id, datetime(2026, 12, 28, 9, 0))
    database.create_task(TaskDetails(1, "Buy strings", 10, TODAY))
    wednesday = TODAY + timedelta(days=2)

    database.create_routine_tasks(wednesday)

    assert descriptions(database.list_completed(TODAY, TODAY)) == ["Chords"]
    assert descriptions(database.list_today(wednesday)) == ["Buy strings", "Chords"]


def test_routine_task_cannot_be_deleted_or_change_day(database):
    add_routine(database, "FREQ=DAILY", TODAY)
    database.create_routine_tasks(TODAY)
    [task] = database.list_today(TODAY)

    with pytest.raises(RoutineTaskError, match="deleted"):
        database.delete_task(task.id)
    with pytest.raises(RoutineTaskError, match="day"):
        database.update_task(task.id, TaskDetails(2, "Chords", 20, TOMORROW))

    shorter = database.update_task(task.id, TaskDetails(2, "Chords", 10, TODAY))
    assert shorter.duration_minutes == 10


def test_deleting_a_routine_keeps_what_was_done(database):
    routine = add_routine(database, "FREQ=DAILY", TODAY)
    database.create_routine_tasks(TODAY)
    [monday] = database.list_today(TODAY)
    database.set_completed(monday.id, datetime(2026, 12, 28, 9, 0))
    database.create_routine_tasks(TOMORROW)
    assert len(database.list_by_goal(2)) == 2

    assert database.delete_routine(routine.id) is True

    assert [task.id for task in database.list_by_goal(2)] == [monday.id]


def test_old_weekdays_become_an_rrule(database):
    with database.connect() as connection:
        connection.execute("DROP TABLE routines")
        connection.execute(
            "CREATE TABLE routines (id INTEGER PRIMARY KEY, goal_id INTEGER NOT NULL,"
            " description TEXT NOT NULL, duration_minutes INTEGER NOT NULL,"
            " weekdays TEXT NOT NULL, created_at TEXT NOT NULL)"
        )
        connection.execute(
            "INSERT INTO routines VALUES (1, 2, 'Chords', 20, '0,2,6',"
            " '2026-12-28T09:00:00')"
        )

    database.init()
    database.init()  # the second time, there is nothing left to change

    [routine] = database.list_routines(2)
    assert routine.rrule == "FREQ=WEEKLY;BYDAY=MO,WE,SU"
    assert routine.starts_on == TODAY
