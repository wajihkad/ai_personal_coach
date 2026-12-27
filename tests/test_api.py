from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from coach.api.app import app
from coach.config import settings
from coach.storage.sqlite import SqliteDatabase
from tests.conftest import add_sample_actions


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    with TestClient(app) as client:
        add_sample_actions(SqliteDatabase(tmp_path / "coach.db"))
        yield client


def test_get_today(client):
    response = client.get("/today")
    assert response.status_code == 200
    assert response.json()[0] == {
        "id": 1,
        "domain": "Chess",
        "description": "Play one slow game",
        "durationMinutes": 30,
        "status": "pending",
    }


def test_tick_is_still_there_after_restart(client):
    assert client.patch("/actions/1", json={"status": "done"}).status_code == 200
    with TestClient(app) as restarted:
        assert restarted.get("/today").json()[0]["status"] == "done"


def test_unknown_action_returns_404(client):
    assert client.patch("/actions/999", json={"status": "done"}).status_code == 404


def test_invalid_status_is_rejected(client):
    assert client.patch("/actions/1", json={"status": "banana"}).status_code == 422
