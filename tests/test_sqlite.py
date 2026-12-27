from __future__ import annotations

import pytest

from coach.models import Status
from coach.storage.sqlite import SqliteDatabase


@pytest.fixture()
def database(tmp_path) -> SqliteDatabase:
    database = SqliteDatabase(tmp_path / "test.db")
    database.init()
    return database


def test_empty_database_gets_three_pending_actions(database):
    today = database.list_today()
    assert [a.domain for a in today] == ["Chess", "Guitar", "Piano"]
    assert all(a.status == Status.PENDING for a in today)


def test_init_twice_keeps_the_data(database):
    first = database.list_today()[0]
    database.set_status(first.id, Status.DONE)
    database.init()
    today = database.list_today()
    assert len(today) == 3
    assert today[0].status == Status.DONE


def test_set_status_changes_only_one_action(database):
    chess, guitar, piano = database.list_today()
    updated = database.set_status(guitar.id, Status.DONE)
    assert updated.status == Status.DONE
    assert [a.status for a in database.list_today()] == [
        Status.PENDING,
        Status.DONE,
        Status.PENDING,
    ]


def test_set_status_unknown_id_returns_none(database):
    assert database.set_status(999, Status.DONE) is None


def test_list_today_ignores_other_days(database):
    with database.connect() as connection:
        connection.execute("UPDATE actions SET date = '2020-01-01' WHERE id = 1")
    assert [a.domain for a in database.list_today()] == ["Guitar", "Piano"]
