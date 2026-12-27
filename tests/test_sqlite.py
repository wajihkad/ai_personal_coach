from __future__ import annotations

import pytest

from coach.models import Status
from coach.storage.database import UnknownGoalError
from coach.storage.sqlite import SqliteDatabase
from tests.conftest import add_sample_actions


@pytest.fixture()
def database(tmp_path) -> SqliteDatabase:
    database = SqliteDatabase(tmp_path / "test.db")
    database.init()
    return database


@pytest.fixture()
def database_with_actions(database) -> SqliteDatabase:
    add_sample_actions(database)
    return database


def test_new_database_has_goals_but_no_actions(database):
    goals = database.list_goals()
    assert [goal.domain for goal in goals] == ["Chess", "Guitar", "Piano"]
    assert database.list_today() == []


def test_create_action_adds_a_pending_action_for_today(database):
    created = database.create_action(2, "Practise chord changes", 20)
    assert created.domain == "Guitar"
    assert created.duration_minutes == 20
    assert created.status == Status.PENDING
    assert database.list_today() == [created]


def test_create_action_with_unknown_goal_is_rejected(database):
    with pytest.raises(UnknownGoalError, match="999"):
        database.create_action(999, "Play", 30)
    assert database.list_today() == []


def test_list_today_reads_the_domain_from_the_goal(database_with_actions):
    today = database_with_actions.list_today()
    assert [a.domain for a in today] == ["Chess", "Guitar", "Piano"]
    assert all(a.status == Status.PENDING for a in today)


def test_init_twice_keeps_the_data(database_with_actions):
    first = database_with_actions.list_today()[0]
    database_with_actions.set_status(first.id, Status.DONE)
    database_with_actions.init()
    today = database_with_actions.list_today()
    assert len(today) == 3
    assert today[0].status == Status.DONE


def test_set_status_changes_only_one_action(database_with_actions):
    chess, guitar, piano = database_with_actions.list_today()
    updated = database_with_actions.set_status(guitar.id, Status.DONE)
    assert updated.status == Status.DONE
    assert [a.status for a in database_with_actions.list_today()] == [
        Status.PENDING,
        Status.DONE,
        Status.PENDING,
    ]


def test_set_status_unknown_id_returns_none(database):
    assert database.set_status(999, Status.DONE) is None


def test_list_today_ignores_other_days(database_with_actions):
    with database_with_actions.connect() as connection:
        connection.execute("UPDATE actions SET date = '2020-01-01' WHERE id = 1")
    assert [a.domain for a in database_with_actions.list_today()] == ["Guitar", "Piano"]
