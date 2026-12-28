from __future__ import annotations

import httpx
import openai
import pytest
from fastapi.testclient import TestClient

from coach.api.app import app, get_openai_client
from coach.config import settings
from coach.storage.sqlite import SqliteDatabase
from tests.conftest import add_sample_actions
from tests.fake_openai import FakeClient, calls_tools, create_action_call, replies


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    with TestClient(app) as client:
        add_sample_actions(SqliteDatabase(tmp_path / "coach.db"))
        yield client
    app.dependency_overrides.clear()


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


def test_chat_replies_and_adds_the_action_to_today(client):
    fake = FakeClient(
        calls_tools(create_action_call("a", 1, "Solve 5 puzzles", 15)),
        replies("15 min of chess."),
    )
    app.dependency_overrides[get_openai_client] = lambda: fake

    response = client.post("/chat", json={"message": "15 min of chess please"})

    assert response.status_code == 200
    assert response.json() == {"reply": "15 min of chess."}
    assert client.get("/today").json()[-1]["description"] == "Solve 5 puzzles"


def test_chat_rejects_an_empty_message(client):
    app.dependency_overrides[get_openai_client] = lambda: FakeClient(replies("Hi"))
    assert client.post("/chat", json={"message": ""}).status_code == 422


def test_chat_without_api_key_returns_503(client, monkeypatch):
    monkeypatch.setattr(settings, "openai_api_key", "")
    assert client.post("/chat", json={"message": "Hello"}).status_code == 503


def test_chat_returns_502_when_openai_fails(client):
    def no_network(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no network")

    broken = openai.OpenAI(
        api_key="fake",
        max_retries=0,
        http_client=httpx.Client(transport=httpx.MockTransport(no_network)),
    )
    app.dependency_overrides[get_openai_client] = lambda: broken
    assert client.post("/chat", json={"message": "Hello"}).status_code == 502
