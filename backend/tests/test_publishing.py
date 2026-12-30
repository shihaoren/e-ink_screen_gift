import json
import secrets
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from time import time

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.preview_api import _assets
from app.rendering import PANEL_565F
from app.services import publication_files
from tests.simulate_esp32 import (
    API,
    GUARD,
    PANEL,
    SimulatedESP32,
    auth,
    compare_pixels,
    isolated_settings,
)
from tests.simulate_esp32 import test_picture as picture


@pytest.fixture
def settings(tmp_path):
    return isolated_settings(tmp_path)


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as session:
        yield session


@pytest.fixture
def esp(client, settings):
    return SimulatedESP32(client, settings.publish_device_token)


def web(client):
    return auth(client.app.state.settings.publish_web_token)


def preview(client, draft=None):
    if not _assets().font.is_file():
        pytest.skip("请配置 INK_RENDER_FONT")
    response = client.post(API + "/preview", headers=web(client), json=draft or {"text": "你好"})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert int(time()) < int(response.headers["x-preview-expires-at"]) <= time() + 900
    return response


def confirm(client, response, key=None):
    return client.post(
        API + "/publications",
        json={"preview_id": response.headers["x-preview-id"]},
        headers=web(client) | {"Idempotency-Key": key or secrets.token_hex(12)},
    )


def publish(client, text="测试"):
    result = confirm(client, preview(client, {"text": text}))
    assert result.status_code == 202
    return result.json()


def status(client, revision="latest"):
    response = client.get(f"{API}/publications/{revision}", headers=web(client))
    assert response.status_code == 200
    return response.json()


def retry(client, revision=1, key="retry"):
    return client.post(
        f"{API}/publications/{revision}/retry",
        headers=web(client) | {"Idempotency-Key": key},
    )


def test_disabled_and_config_validation(tmp_path, settings, monkeypatch):
    with TestClient(create_app(Settings(tmp_path))) as client:
        assert client.get(API + "/publications/latest").status_code == 503
        assert client.post(API + "/device/check", json={}).status_code == 503
    assert not (tmp_path / "publications").exists()
    for invalid in (
        replace(settings, publish_web_token=""),
        replace(settings, publish_device_token=settings.publish_web_token),
        replace(settings, wifi_device_token=settings.publish_device_token),
        replace(settings, publish_device_token="too-short"),
    ):
        with pytest.raises(ValueError, match="发布"), TestClient(create_app(invalid)):
            pass
    monkeypatch.setenv("INK_PUBLISH_WEB_TOKEN", settings.publish_web_token)
    monkeypatch.setenv("INK_PUBLISH_DEVICE_TOKEN", settings.publish_device_token)
    config = Settings.from_env()
    assert config.publish_web_token == settings.publish_web_token
    assert config.publish_device_token == settings.publish_device_token
    assert settings.publish_device_token not in repr(config)


def test_access_and_limits(client, esp, settings):
    assert status(client)["status"] == "idle"
    assert esp.check() is None
    for path, method, token in (
        ("/preview", "post", esp.headers),
        ("/publications", "post", esp.headers),
        ("/publications/latest", "get", esp.headers),
        ("/publications/1/retry", "post", esp.headers),
        ("/device/check", "post", web(client)),
        ("/device/frames/" + "0" * 64, "get", web(client)),
        ("/device/reports", "post", web(client)),
    ):
        result = client.request(method, API + path, headers=token)
        assert result.status_code == 401
        assert result.headers["cache-control"] == "no-store"
        assert settings.publish_web_token not in result.text
    path = API + "/publications"
    assert client.post(path, json={}, headers=web(client)).status_code == 422
    headers = web(client) | {"Idempotency-Key": "operation"}
    result = client.post(path, json={"title": "private-marker"}, headers=headers)
    assert result.status_code == 422 and "private-marker" not in result.text
    assert client.post(path, json={"data": "x" * 5000}, headers=headers).status_code == 413
    assert client.post(path, content=b"{}", headers=headers).status_code == 415
    assert client.get(path + "/0", headers=headers).status_code == 422


def test_private_preview_is_frozen_and_not_static(client, esp, settings, monkeypatch):
    draft = picture()
    calendar = client.app.state.calendar
    day = calendar.today()
    monkeypatch.setattr(
        calendar, "today", lambda: replace(day, special_name="纪念日", special_type="anniversary")
    )
    private = preview(client, draft)
    public = client.post(API + "/preview", json=draft)
    assert public.status_code == 200 and public.content != private.content
    assert "x-preview-id" not in public.headers
    assert esp.check() is None
    assert not list((settings.data_dir / "publications").iterdir())
    monkeypatch.setattr(calendar, "today", lambda: pytest.fail("发布不应重新绘制"))
    accepted = confirm(client, private)
    assert accepted.status_code == 202
    assert status(client)["status"] == "queued"
    esp.cycle()
    assert esp.trace == ["downloading", "waiting_refresh", "starting", "completed"]
    assert esp.now == GUARD + 33 and esp.initializations == 1
    assert esp.check() is None
    compare_pixels(private.content, esp.frame)
    (folder,) = (settings.data_dir / "publications").iterdir()
    assert (folder / "preview.png").read_bytes() == private.content
    assert (folder / "photo.original").is_file()
    assert (
        json.loads((folder / "content.json").read_bytes())["snapshot"]["special_name"] == "纪念日"
    )
    assert client.get("/data/publications/" + folder.name + "/frame.bin").status_code == 404
    info = status(client)
    assert info["last_success_revision"] == info["revision"] == 1
    assert info["status"] == "completed" and not info["can_retry"]
    assert draft["title"] not in str(info)
    assert retry(client).status_code == 409


def test_idempotent_after_restart_and_lost_receipt(settings):
    with TestClient(create_app(settings)) as client:
        draft = preview(client)
        first = confirm(client, draft, "same").json()
        other = preview(client, {"title": "另一个"})
        assert confirm(client, other, "same").status_code == 409
        esp = SimulatedESP32(client, settings.publish_device_token)
        esp.cycle(offline=True)
        assert status(client)["status"] == "starting"
        assert esp.nvs.pending
    with TestClient(create_app(settings)) as client:
        assert confirm(client, draft, "same").json() == first
        assert confirm(client, draft, "another").json() == first
        assert confirm(client, other).status_code == 410
        reboot = SimulatedESP32(client, settings.publish_device_token, esp.nvs)
        receipt = esp.nvs.pending
        reboot.cycle()
        assert reboot.initializations == reboot.downloads == 0
        assert status(client)["status"] == "completed"
        assert reboot.send(receipt) == 204
        assert reboot.send(receipt | {"status": "starting"}) == 409
        assert reboot.check() is None


def test_preview_expired_evicted_or_reconfigured(client, monkeypatch):
    draft = preview(client)
    with monkeypatch.context() as change:
        change.setattr(publication_files, "time", lambda: time() + 901)
        assert confirm(client, draft).status_code == 410
    with monkeypatch.context() as change:
        change.setattr(publication_files, "CACHE_BYTES", 240000)
        older, newer = preview(client), preview(client)
        assert confirm(client, older).status_code == 410
    service = client.app.state.publishing
    service.profile = replace(PANEL_565F, rotation=270)
    assert confirm(client, newer).status_code == 409
    assert status(client)["status"] == "idle"


def test_concurrent_confirmation_and_conflicting_tabs(client):
    one = preview(client)
    two = preview(client, {"text": "另一个页面"})
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: confirm(client, one, "double"), range(4)))
    assert {result.status_code for result in results} == {202}
    assert {result.json()["attempt_id"] for result in results} == {1}
    assert confirm(client, two).status_code == 409
    assert len(list(client.app.state.publishing.root.iterdir())) == 1


@pytest.mark.parametrize("failure", ["disk", "sql"])
def test_save_failure_does_not_change_target(client, esp, monkeypatch, failure):
    publish(client)
    old = esp.check()
    draft = preview(client, {"title": "第二版"})
    service = client.app.state.publishing
    if failure == "disk":

        def no_space(_):
            raise OSError("private-marker")

        monkeypatch.setattr(publication_files.os, "fsync", no_space)
    else:
        with service.transaction(write=True) as db:
            db.execute(
                "CREATE TRIGGER full BEFORE INSERT ON publish_keys BEGIN "
                "SELECT RAISE(ABORT,'private-marker'); END"
            )
    response = confirm(client, draft)
    assert response.status_code == 503 and "private-marker" not in response.text
    assert status(client)["status"] == "queued" and esp.check() == old
    assert esp.download()


def test_storage_corruption(client, esp):
    publish(client)
    esp.check()
    (folder,) = client.app.state.publishing.root.iterdir()
    (folder / "frame.bin").write_bytes(b"bad")
    assert not esp.download()
    assert esp.initializations == 0
    assert status(client)["reason"] == "download_error"


@pytest.mark.parametrize(
    "corrupt,reason",
    [
        (lambda b: b[:-1], "length_mismatch"),
        (lambda b: b + b"x", "length_mismatch"),
        (lambda b: b"\x71" + b[1:], "invalid_color"),
        (lambda b: b"\x17" + b[1:], "invalid_color"),
        (lambda b: bytes([(b[0] + 1) % 7]) + b[1:], "crc_mismatch"),
    ],
)
def test_corrupt_transfer_and_manual_retry(client, esp, corrupt, reason):
    publish(client)
    original = esp.check()
    assert not esp.download(corrupt)
    assert esp.initializations == 0 and esp.downloads == 3
    result = status(client)
    assert result["reason"] == reason and result["can_retry"]
    assert result["last_success_revision"] is None
    assert esp.check() is None
    again = retry(client)
    assert again.status_code == 202 and retry(client).json() == again.json()
    assert retry(client, key="another").status_code == 409
    new = esp.check()
    assert new["attempt_id"] != original["attempt_id"]
    assert new["frame_id"] == original["frame_id"]
    esp.cycle()
    assert esp.initializations == 1 and status(client)["status"] == "completed"


def test_superseded_while_waiting(client, esp):
    publish(client)
    old = esp.check()
    assert esp.download()
    esp.now = 179
    assert not esp.start()
    waiting = status(client)
    assert waiting["status"] == "waiting_refresh" and waiting["remaining_seconds"] <= 1
    publish(client, "版本二")
    publish(client, "版本三")
    esp.now = 180
    assert not esp.start()
    assert status(client, 1)["status"] == status(client, 2)["status"] == "superseded"
    assert esp.initializations == 0
    assert (
        client.get(API + "/device/frames/" + old["frame_id"], headers=esp.headers).status_code
        == 404
    )
    esp.cycle()
    assert status(client)["last_success_revision"] == 3


def test_old_completion_cannot_overwrite_latest(client, esp):
    publish(client)
    esp.check()
    assert esp.download()
    esp.now = GUARD
    assert esp.start()
    receipt = esp.nvs.in_progress
    publish(client, "更新了")
    esp.finish()
    assert status(client, 1)["status"] == "completed"
    assert status(client)["status"] == "queued"
    assert status(client)["last_success_revision"] == 1
    esp.cycle()
    assert esp.trace.count("waiting_refresh") == 1
    assert esp.send(receipt) == 204
    assert status(client)["last_success_revision"] == 2


def test_duplicate_frame_and_guide_recovery(client, esp):
    publish(client)
    esp.cycle()
    original = status(client)
    publish(client)
    esp.cycle()
    same = status(client)
    assert same["status"] == "unchanged"
    assert same["last_success_at"] == original["last_success_at"]
    assert esp.initializations == esp.downloads == 1
    esp.nvs.screen, esp.nvs.applied = "guide", None
    esp.cycle()
    assert status(client)["status"] == "completed" and esp.initializations == 2
    assert status(client)["attempt_id"] != same["attempt_id"]


@pytest.mark.parametrize("failure", ["power_loss", "busy_timeout"])
def test_stop_after_hardware_failure(client, esp, settings, failure):
    publish(client)
    esp.check()
    assert esp.download()
    esp.now = GUARD
    assert esp.start()
    if failure == "busy_timeout":
        esp.finish(busy_timeout=True)
    reboot = SimulatedESP32(client, settings.publish_device_token, esp.nvs)
    reboot.cycle()
    info = status(client)
    assert info["status"] == ("unknown" if failure == "power_loss" else "failed")
    assert info["blocked_reason"] == failure and info["last_success_at"] is None
    assert not info["can_retry"] and retry(client).status_code == 409
    publish(client, "新发布不能解除硬件停机")
    assert reboot.check() is None and reboot.initializations == 0


def test_panel_and_protocol_mismatch(client, esp):
    publish(client)
    body = {"protocol": 1, "panel": PANEL, "screen": "unknown"}
    for key, value in (
        ("model", "other"),
        ("height", 600),
        ("width", 448),
        ("rotation", 270),
        ("encoding", "other"),
        ("row_bytes", 301),
        ("frame_bytes", 134401),
    ):
        request = body | {"panel": PANEL | {key: value}}
        assert (
            client.post(API + "/device/check", json=request, headers=esp.headers).status_code == 409
        )
    result = client.post(API + "/device/check", json=body | {"protocol": 2}, headers=esp.headers)
    assert result.status_code == 409
    assert status(client)["last_seen"] is None


def test_report_order_identity_and_crc(client, esp):
    publish(client)
    task = esp.check()
    crc = task["crc32"]
    assert esp.send(esp.event("completed", crc32=crc)) == 409
    assert esp.send(esp.event("unchanged", crc32=crc)) == 409
    for field, value in (("revision", 2), ("attempt_id", 5), ("frame_id", "0" * 64)):
        assert esp.send(esp.event("downloading") | {field: value}) == 409
    assert esp.send(esp.event("waiting_refresh", crc32=crc ^ 1)) == 409
    assert esp.send(esp.event("failed")) == 422
    progress = esp.event("downloading")
    assert esp.send(progress) == 204
    assert esp.send(esp.event("starting", crc32=crc ^ 1)) == 409
    start = esp.event("starting", crc32=crc)
    assert esp.send(start) == esp.send(start) == 204
    assert esp.send(progress) == 204
    assert status(client)["status"] == "starting"
    assert esp.send(esp.event("completed", crc32=crc ^ 1)) == 409
    assert esp.send(esp.event("completed", crc32=crc)) == 204
    assert esp.send(start) == 409
    assert esp.send(esp.event("failed", reason="busy_timeout")) == 204
    assert status(client)["status"] == "completed"
