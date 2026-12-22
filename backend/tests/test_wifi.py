import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services import wifi

CONFIG = "/api/wifi/config"
STATUS = "/api/wifi/status"
WEB = {"Authorization": "Bearer " + "w" * 32}
DEVICE = {"Authorization": "Bearer " + "d" * 32}
HOME = {"ssid": "测试家用网络", "password": "synthetic-test-only"}


def make_app(tmp_path):
    return create_app(Settings(tmp_path, "w" * 32, "d" * 32, "lab-phone"))


@pytest.fixture
def client(tmp_path):
    with TestClient(make_app(tmp_path)) as running:
        yield running


def queue(client):
    assert client.get(CONFIG, headers=DEVICE).status_code == 204
    response = client.post(CONFIG, headers=WEB, json=HOME)
    assert response.status_code == 202
    return response.json()["id"]


def report(client, revision, status, reason=""):
    return client.post(
        STATUS, headers=DEVICE, json={"id": revision, "status": status, "reason": reason}
    )


def test_end_to_end(client, tmp_path):
    assert client.post(CONFIG, headers=WEB, json=HOME).status_code == 409
    revision = queue(client)
    assert client.get(STATUS, headers=WEB).json()["status"] == "queued"
    with ThreadPoolExecutor(2) as executor:
        replies = list(executor.map(lambda _: client.get(CONFIG, headers=DEVICE), range(2)))
    assert sorted(reply.status_code for reply in replies) == [200, 204]
    body = next(reply for reply in replies if reply.status_code == 200)
    assert body.json() == {"id": revision, **HOME}
    assert int(body.headers["content-length"]) == len(body.content) <= 1024
    assert body.headers["cache-control"] == "no-store"
    assert "content-encoding" not in body.headers
    assert "transfer-encoding" not in body.headers
    assert client.post(CONFIG, headers=WEB, json=HOME).status_code == 409
    assert report(client, revision, "connected").status_code == 204
    assert client.get(STATUS, headers=WEB).json()["status"] == "delivered"
    assert report(client, revision, "verifying").status_code == 204
    assert report(client, revision, "connected").status_code == 204
    assert report(client, revision, "connected").status_code == 204  # reboot replay
    assert report(client, revision, "failed", "join_timeout").status_code == 204
    assert report(client, revision, "verifying").status_code == 409
    assert client.get(STATUS, headers=WEB).json()["status"] == "connected"
    for file in tmp_path.glob("screen.sqlite3*"):
        assert all(value.encode() not in file.read_bytes() for value in HOME.values())


def test_failed_attempt_can_be_replaced(client):
    first = queue(client)
    assert client.get(CONFIG, headers=DEVICE).status_code == 200
    assert report(client, first, "failed", "join_timeout").status_code == 204
    assert client.get(STATUS, headers=WEB).json()["reason"] == "join_timeout"
    second = queue(client)
    assert second == first + 1
    assert report(client, first, "verifying").status_code == 409
    assert report(client, first, "connected").status_code == 204
    assert client.get(STATUS, headers=WEB).json()["id"] == second


def test_token_roles_and_redacted_errors(client):
    for response in (
        client.get(CONFIG),
        client.get(CONFIG, headers=WEB),
        client.get(STATUS, headers=DEVICE),
        client.post(STATUS, headers=WEB, json={"id": 1, "status": "connected"}),
        client.post(CONFIG, headers=DEVICE, json=HOME),
    ):
        assert response.status_code == 401
        assert response.headers["cache-control"] == "no-store"

    for value in (
        {**HOME, "ssid": "界" * 11},
        {**HOME, "ssid": "lab-phone"},
        {**HOME, "password": "abcd\0efgh"},
        {**HOME, "password": 123456789},
        {**HOME, "password": "界" * 22},
        {**HOME, "ssid": "\ud800"},
    ):
        response = client.post(
            CONFIG,
            headers={**WEB, "Content-Type": "application/json"},
            content=json.dumps(value),
        )
        assert response.status_code == 422
        assert HOME["password"] not in response.text
        assert value["ssid"] not in response.text
    response = client.post(
        CONFIG,
        headers={**WEB, "Content-Type": "application/json"},
        content=b"x" * 4097,
    )
    assert response.status_code == 413
    assert report(client, 0, "connected").status_code == 422
    assert report(client, 2**32, "verifying").status_code == 422
    assert report(client, 1, "failed").status_code == 422


def test_restart_and_expiry(tmp_path, monkeypatch):
    with TestClient(make_app(tmp_path)) as first:
        revision = queue(first)
    with TestClient(make_app(tmp_path)) as second:
        assert second.get(STATUS, headers=WEB).json()["status"] == "expired"
        new_id = queue(second)
        assert new_id == revision + 1
        now = wifi.monotonic()
        monkeypatch.setattr(wifi, "monotonic", lambda: now + wifi.QUEUE_TTL + 1)
        assert second.get(CONFIG, headers=DEVICE).status_code == 204
        assert second.get(STATUS, headers=WEB).json()["status"] == "expired"
        delivered = queue(second)
        assert second.get(CONFIG, headers=DEVICE).status_code == 200
        assert report(second, delivered, "verifying").status_code == 204
    with TestClient(make_app(tmp_path)) as third:
        assert third.get(STATUS, headers=WEB).json()["status"] == "verifying"
        wall_clock = wifi.time()
        monkeypatch.setattr(wifi, "time", lambda: wall_clock + wifi.TRIAL_TTL + 1)
        assert report(third, delivered, "verifying").status_code == 409
        assert report(third, delivered, "connected").status_code == 204
        assert third.get(STATUS, headers=WEB).json()["status"] == "connected"


def test_disabled_without_configuration(tmp_path):
    with TestClient(create_app(Settings(tmp_path))) as unconfigured:
        assert unconfigured.get(CONFIG, headers=DEVICE).status_code == 503
        assert unconfigured.get("/api/v1/health").status_code == 200
