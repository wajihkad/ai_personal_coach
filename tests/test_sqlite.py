from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

import pytest

from coach.models import GoalDetails, MilestoneDetails, TaskDetails
from coach.planning import Planner, RoutineTaskError
from coach.repositories import DuplicateGoalError, UnknownGoalError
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


@pytest.fixture()
def planner(database) -> Planner:
    return Planner(database)


def descriptions(tasks) -> list[str]:
    return [task.description for task in tasks]


def test_new_database_has_goals_but_no_tasks(planner):
    goals = planner.list_goals()
    assert [goal.domain for goal in goals] == ["Chess", "Guitar", "Piano"]
    assert planner.list_today(TODAY) == []


def test_create_goal(planner):
    created = planner.create_goal(GoalDetails("Running", "Run 10 km"))
    assert (created.domain, created.description) == ("Running", "Run 10 km")
    assert created.tasks_left == 0
    assert planner.list_goals()[-1] == created


def test_create_goal_with_a_used_domain_is_rejected(planner):
    before = planner.list_goals()
    with pytest.raises(DuplicateGoalError, match="Chess"):
        planner.create_goal(GoalDetails("Chess", "Another description"))
    assert planner.list_goals() == before


def test_update_goal(planner):
    add_sample_tasks(planner)
    updated = planner.update_goal(1, GoalDetails("Chess", "Reach 1300"))
    assert (updated.domain, updated.description) == ("Chess", "Reach 1300")
    assert updated.tasks_left == 1
    assert planner.list_goals()[0] == updated
    assert planner.update_goal(999, GoalDetails("Running", "Run 10 km")) is None


def test_update_goal_with_a_used_domain_is_rejected(planner):
    before = planner.list_goals()
    with pytest.raises(DuplicateGoalError, match="Guitar"):
        planner.update_goal(1, GoalDetails("Guitar", "Reach 1300"))
    assert planner.list_goals() == before


def test_delete_goal_deletes_what_it_contains_and_nothing_else(planner):
    add_sample_tasks(planner)
    add_routine(planner, "FREQ=DAILY", TODAY)  # of Guitar
    planner.create_routine_tasks(TODAY)
    for task in planner.list_by_goal(2):
        planner.set_completed(task.id, datetime(2026, 12, 28, 9, 0))
    planner.create_milestone(MilestoneDetails(2, "Play one song", None))
    kept = planner.create_milestone(MilestoneDetails(1, "Reach 1100", None))
    chess, _, piano = planner.list_goals()
    chess_tasks = planner.list_by_goal(1)

    assert planner.delete_goal(2) is True

    assert planner.list_goals() == [chess, piano]
    assert planner.list_by_goal(1) == chess_tasks
    assert planner.list_milestones(1) == [kept]
    assert planner.list_by_goal(2) == []
    assert planner.list_routines(2) == []
    assert planner.list_milestones(2) == []
    assert planner.list_completed(TODAY, TODAY) == []
    assert planner.delete_goal(2) is False


def test_delete_goal_keeps_a_routine_task_moved_to_another_goal(planner):
    add_routine(planner, "FREQ=DAILY", TODAY)
    planner.create_routine_tasks(TODAY)
    [task] = planner.list_by_goal(2)
    planner.update_task(task.id, TaskDetails(3, "Chords", 20, TODAY))

    planner.delete_goal(2)

    [moved] = planner.list_by_goal(3)
    assert (moved.id, moved.routine_id) == (task.id, None)


def test_sample_goals_do_not_come_back(database, planner):
    for goal in planner.list_goals():
        planner.delete_goal(goal.id)
    database.init()  # the app starts again
    assert planner.list_goals() == []


def test_create_task(planner):
    created = planner.create_task(TaskDetails(2, "Practise chord changes", 20, TODAY))
    assert created.domain == "Guitar"  # read from the goal
    assert created.planned_for == TODAY
    assert created.completed_at is None
    assert planner.list_today(TODAY) == [created]


def test_create_task_with_unknown_goal_is_rejected(planner):
    with pytest.raises(UnknownGoalError, match="999"):
        planner.create_task(TaskDetails(999, "Play", 30, TODAY))
    assert planner.list_today(TODAY) == []


def test_today_keeps_what_was_not_done_before(planner):
    planner.create_task(TaskDetails(1, "Today", 10, TODAY))
    planner.create_task(TaskDetails(1, "Yesterday", 10, YESTERDAY))
    planner.create_task(TaskDetails(1, "Tomorrow", 10, TOMORROW))
    planner.create_task(TaskDetails(1, "Some day", 10, None))
    assert descriptions(planner.list_today(TODAY)) == ["Yesterday", "Today"]


def test_today_shows_what_was_done_today_only(planner):
    old = planner.create_task(TaskDetails(1, "Done yesterday", 10, YESTERDAY))
    late = planner.create_task(TaskDetails(1, "Late, done today", 10, YESTERDAY))
    early = planner.create_task(TaskDetails(1, "Early, done today", 10, TOMORROW))
    planner.set_completed(old.id, datetime(2026, 12, 27, 23, 59))
    planner.set_completed(late.id, datetime(2026, 12, 28, 0, 0))
    planner.set_completed(early.id, datetime(2026, 12, 28, 23, 59))
    assert descriptions(planner.list_today(TODAY)) == [
        "Late, done today",
        "Early, done today",
    ]


def test_list_completed_includes_both_days(planner):
    for day in (26, 27, 28):
        task = planner.create_task(TaskDetails(1, f"Done on {day}", 10, None))
        planner.set_completed(task.id, datetime(2026, 12, day, 23, 59))
    planner.create_task(TaskDetails(1, "Not done", 10, YESTERDAY))

    done = planner.list_completed(YESTERDAY, TODAY)

    assert descriptions(done) == ["Done on 28", "Done on 27"]


def test_list_by_goal_puts_the_tasks_without_a_date_last(planner):
    planner.create_task(TaskDetails(1, "Some day", 10, None))
    planner.create_task(TaskDetails(1, "Tomorrow", 10, TOMORROW))
    planner.create_task(TaskDetails(2, "Another goal", 10, TODAY))
    assert descriptions(planner.list_by_goal(1)) == ["Tomorrow", "Some day"]


def test_list_by_goal_gives_the_last_done_first(planner):
    for day in (26, 28, 27):
        task = planner.create_task(TaskDetails(1, f"Done on {day}", 10, None))
        planner.set_completed(task.id, datetime(2026, 12, day, 9, 0))
    assert descriptions(planner.list_by_goal(1)) == [
        "Done on 28",
        "Done on 27",
        "Done on 26",
    ]


def test_goals_count_only_the_tasks_left(planner):
    add_sample_tasks(planner)
    planner.create_task(TaskDetails(1, "Another one", 10, None))
    planner.set_completed(3, datetime.now())
    assert [goal.tasks_left for goal in planner.list_goals()] == [2, 1, 0]


def test_update_task_keeps_its_progress(planner):
    task = planner.create_task(TaskDetails(1, "Play", 30, TODAY))
    planner.set_completed(task.id, datetime(2026, 12, 28, 10, 0))
    updated = planner.update_task(task.id, TaskDetails(2, "Practise", 15, None))
    assert (updated.domain, updated.description) == ("Guitar", "Practise")
    assert (updated.duration_minutes, updated.planned_for) == (15, None)
    assert updated.completed_at == datetime(2026, 12, 28, 10, 0)


def test_update_task_with_unknown_ids(planner):
    task = planner.create_task(TaskDetails(1, "Play", 30, TODAY))
    assert planner.update_task(999, TaskDetails(1, "Play", 30, TODAY)) is None
    with pytest.raises(UnknownGoalError, match="999"):
        planner.update_task(task.id, TaskDetails(999, "Play", 30, TODAY))


def test_delete_task(planner):
    task = planner.create_task(TaskDetails(1, "Play", 30, TODAY))
    assert planner.delete_task(task.id) is True
    assert planner.delete_task(task.id) is False
    assert planner.list_today(TODAY) == []


def test_set_completed_changes_only_one_task(planner):
    add_sample_tasks(planner)
    now = datetime.now().replace(microsecond=0)
    assert planner.set_completed(2, now).completed_at == now
    today = planner.list_today(date.today())
    assert [task.completed_at for task in today] == [None, now, None]
    assert planner.set_completed(2, None).completed_at is None


def test_set_completed_unknown_id_returns_none(planner):
    assert planner.set_completed(999, datetime.now()) is None


def test_init_twice_keeps_the_data(database, planner):
    add_sample_tasks(planner)
    database.init()
    assert len(planner.list_today(date.today())) == 3


def test_old_actions_become_tasks(database, planner):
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

    assert [task.id for task in planner.list_today(TODAY)] == [4]
    done = [t for t in planner.list_today(YESTERDAY) if t.completed_at]
    assert descriptions(done) == ["Done"]


def add_routine_task(database, routine_id: int | None, day: str) -> None:
    with database.connect() as connection:
        connection.execute(
            "INSERT INTO tasks (goal_id, description, duration_minutes, created_at,"
            " planned_for, routine_id) VALUES (2, 'Chords', 20, ?, ?, ?)",
            (f"{day}T08:00:00", day, routine_id),
        )


def test_a_routine_has_only_one_task_per_day(database, planner):
    add_routine(planner, MONDAY_AND_WEDNESDAY, TODAY)
    add_routine_task(database, 1, "2026-12-28")
    add_routine_task(database, 1, "2026-12-30")  # another day is fine
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        add_routine_task(database, 1, "2026-12-28")


def test_single_tasks_can_be_the_same_on_one_day(database, planner):
    add_routine_task(database, None, "2026-12-28")
    add_routine_task(database, None, "2026-12-28")
    assert descriptions(planner.list_today(TODAY)) == ["Chords", "Chords"]


def test_tasks_from_before_routines_are_kept(database, planner):
    task = planner.create_task(TaskDetails(1, "Play", 30, TODAY))
    with database.connect() as connection:  # go back to the old tables
        connection.execute("DROP INDEX one_task_per_routine_and_day")
        connection.execute("ALTER TABLE tasks DROP COLUMN routine_id")
        connection.execute("DROP TABLE routines")

    database.init()
    database.init()  # the second time, the column is already there

    assert planner.list_today(TODAY) == [task]


def test_routine_tasks_are_created_on_the_right_days(planner):
    add_routine(planner, MONDAY_AND_WEDNESDAY, TODAY)  # TODAY is a Monday
    created_on = []
    for days in range(7):
        day = TODAY + timedelta(days=days)
        planner.create_routine_tasks(day)
        if day in [task.planned_for for task in planner.list_today(day)]:
            created_on.append(day)
    assert created_on == [date(2026, 12, 28), date(2026, 12, 30)]


def test_routine_task_is_created_once_and_stays_done(planner):
    add_routine(planner, "FREQ=DAILY", TODAY)
    planner.create_routine_tasks(TODAY)
    [task] = planner.list_today(TODAY)
    planner.set_completed(task.id, datetime(2026, 12, 28, 9, 0))

    planner.create_routine_tasks(TODAY)

    [same_task] = planner.list_today(TODAY)
    assert same_task.id == task.id
    assert same_task.completed_at is not None


def test_missed_routine_task_stays_until_the_next_one(planner):
    add_routine(planner, MONDAY_AND_WEDNESDAY, TODAY)
    shown = []
    for days in range(3):  # Monday, Tuesday, Wednesday
        day = TODAY + timedelta(days=days)
        planner.create_routine_tasks(day)
        shown.append([task.planned_for.day for task in planner.list_today(day)])
    assert shown == [[28], [28], [30]]


def test_done_routine_tasks_and_single_tasks_are_never_replaced(planner):
    add_routine(planner, MONDAY_AND_WEDNESDAY, TODAY)
    planner.create_routine_tasks(TODAY)
    [monday] = planner.list_today(TODAY)
    planner.set_completed(monday.id, datetime(2026, 12, 28, 9, 0))
    planner.create_task(TaskDetails(1, "Buy strings", 10, TODAY))
    wednesday = TODAY + timedelta(days=2)

    planner.create_routine_tasks(wednesday)

    assert descriptions(planner.list_completed(TODAY, TODAY)) == ["Chords"]
    assert descriptions(planner.list_today(wednesday)) == ["Buy strings", "Chords"]


def test_routine_task_cannot_be_deleted_or_change_day(planner):
    add_routine(planner, "FREQ=DAILY", TODAY)
    planner.create_routine_tasks(TODAY)
    [task] = planner.list_today(TODAY)

    with pytest.raises(RoutineTaskError, match="deleted"):
        planner.delete_task(task.id)
    with pytest.raises(RoutineTaskError, match="day"):
        planner.update_task(task.id, TaskDetails(2, "Chords", 20, TOMORROW))

    shorter = planner.update_task(task.id, TaskDetails(2, "Chords", 10, TODAY))
    assert shorter.duration_minutes == 10


def test_deleting_a_routine_keeps_what_was_done(planner):
    routine = add_routine(planner, "FREQ=DAILY", TODAY)
    planner.create_routine_tasks(TODAY)
    [monday] = planner.list_today(TODAY)
    planner.set_completed(monday.id, datetime(2026, 12, 28, 9, 0))
    planner.create_routine_tasks(TOMORROW)
    assert len(planner.list_by_goal(2)) == 2

    assert planner.delete_routine(routine.id) is True

    assert [task.id for task in planner.list_by_goal(2)] == [monday.id]


def test_old_weekdays_become_an_rrule(database, planner):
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

    [routine] = planner.list_routines(2)
    assert routine.rrule == "FREQ=WEEKLY;BYDAY=MO,WE,SU"
    assert routine.starts_on == TODAY


def test_a_failed_transaction_saves_nothing(database, planner):
    with pytest.raises(UnknownGoalError), database.transaction() as saved:
        saved.tasks.create(TaskDetails(1, "Play", 30, TODAY))
        saved.tasks.create(TaskDetails(999, "Play", 30, TODAY))
    assert planner.list_today(TODAY) == []


def test_milestones_reached_first_then_the_next_day(planner):
    planner.create_milestone(MilestoneDetails(1, "No day", None))
    planner.create_milestone(MilestoneDetails(1, "Tomorrow", TOMORROW))
    planner.create_milestone(MilestoneDetails(1, "Today", TODAY))
    reached = planner.create_milestone(MilestoneDetails(1, "Reached", None))
    planner.create_milestone(MilestoneDetails(2, "Another goal", TODAY))
    planner.set_reached(reached.id, YESTERDAY)
    assert descriptions(planner.list_milestones(1)) == [
        "Reached",
        "Today",
        "Tomorrow",
        "No day",
    ]


def test_update_milestone_keeps_when_it_was_reached(planner):
    milestone = planner.create_milestone(MilestoneDetails(1, "Reach 1100", TODAY))
    assert milestone.reached_on is None
    planner.set_reached(milestone.id, TODAY)
    updated = planner.update_milestone(
        milestone.id, MilestoneDetails(1, "Reach 1150", None)
    )
    assert (updated.description, updated.due_on) == ("Reach 1150", None)
    assert updated.reached_on == TODAY
    assert planner.set_reached(milestone.id, None).reached_on is None


def test_finishing_a_task_does_not_reach_a_milestone(planner):
    milestone = planner.create_milestone(MilestoneDetails(1, "Reach 1100", TODAY))
    task = planner.create_task(TaskDetails(1, "Play", 30, TODAY))
    planner.set_completed(task.id, datetime.now())
    assert planner.list_milestones(1) == [milestone]


def test_milestone_with_unknown_ids(planner):
    with pytest.raises(UnknownGoalError, match="999"):
        planner.create_milestone(MilestoneDetails(999, "Reach 1100", None))
    assert planner.update_milestone(999, MilestoneDetails(1, "Reach", None)) is None
    assert planner.set_reached(999, TODAY) is None
    assert planner.delete_milestone(999) is False
