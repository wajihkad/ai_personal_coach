from __future__ import annotations

import pytest

from coach.config import settings
from coach.models import Status
from coach.storage import actions
from coach.storage.db import connect, init_db


@pytest.fixture(autouse=True)
def temporary_db(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    init_db()


def test_empty_database_gets_three_pending_actions():
    today = actions.list_today()
    assert [a.domain for a in today] == ["Chess", "Guitar", "Piano"]
    assert all(a.status == Status.PENDING for a in today)


def test_init_db_twice_keeps_the_data():
    first = actions.list_today()[0]
    actions.set_status(first.id, Status.DONE)
    init_db()
    today = actions.list_today()
    assert len(today) == 3
    assert today[0].status == Status.DONE


def test_set_status_changes_only_one_action():
    chess, guitar, piano = actions.list_today()
    updated = actions.set_status(guitar.id, Status.DONE)
    assert updated.status == Status.DONE
    assert [a.status for a in actions.list_today()] == [
        Status.PENDING,
        Status.DONE,
        Status.PENDING,
    ]


def test_set_status_unknown_id_returns_none():
    assert actions.set_status(999, Status.DONE) is None


def test_list_today_ignores_other_days():
    with connect() as connection:
        connection.execute("UPDATE actions SET date = '2020-01-01' WHERE id = 1")
    assert [a.domain for a in actions.list_today()] == ["Guitar", "Piano"]
