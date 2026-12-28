from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest

from coach.storage.database import UnknownGoalError
from coach.storage.sqlite import SqliteDatabase
from tests.conftest import add_sample_tasks

TODAY = date(2026, 12, 28)
YESTERDAY = TODAY - timedelta(days=1)
TOMORROW = TODAY + timedelta(days=1)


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
    created = database.create_task(2, "Practise chord changes", 20, TODAY)
    assert created.domain == "Guitar"  # read from the goal
    assert created.planned_for == TODAY
    assert created.completed_at is None
    assert database.list_today(TODAY) == [created]


def test_create_task_with_unknown_goal_is_rejected(database):
    with pytest.raises(UnknownGoalError, match="999"):
        database.create_task(999, "Play", 30, TODAY)
    assert database.list_today(TODAY) == []


def test_today_keeps_what_was_not_done_before(database):
    database.create_task(1, "Today", 10, TODAY)
    database.create_task(1, "Yesterday", 10, YESTERDAY)
    database.create_task(1, "Tomorrow", 10, TOMORROW)
    database.create_task(1, "Some day", 10, None)
    assert descriptions(database.list_today(TODAY)) == ["Yesterday", "Today"]


def test_today_shows_what_was_done_today_only(database):
    old = database.create_task(1, "Done yesterday", 10, YESTERDAY)
    late = database.create_task(1, "Late, done today", 10, YESTERDAY)
    early = database.create_task(1, "Early, done today", 10, TOMORROW)
    database.set_completed(old.id, datetime(2026, 12, 27, 23, 59))
    database.set_completed(late.id, datetime(2026, 12, 28, 0, 0))
    database.set_completed(early.id, datetime(2026, 12, 28, 23, 59))
    assert descriptions(database.list_today(TODAY)) == [
        "Late, done today",
        "Early, done today",
    ]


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
