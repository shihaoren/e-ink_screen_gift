import base64
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.config import Settings
from app.main import create_app
from app.preview_api import _assets
from app.rendering import PANEL_565F, Content, render

URL = "/api/v1/preview"


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(Settings(tmp_path, calendar_file=tmp_path / "absent"))) as client:
        yield client


@pytest.mark.parametrize("photo", [False, True])
def test_preview_is_renderer_png(client, photo, tmp_path):
    if not _assets().font.is_file():
        pytest.skip("请配置 INK_RENDER_FONT")
    draft = {"title": "一份小礼物", "text": "今天也要开心"}
    data = None
    if photo:
        buffer = BytesIO()
        Image.new("RGB", (70, 45), "red").save(buffer, "PNG")
        data = buffer.getvalue()
        draft["img"] = "data:image/png;base64," + base64.b64encode(data).decode()
    before = {p: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    response = client.post(URL, json=draft)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["content-type"] == "image/png"
    expected = render(
        Content(draft["title"], draft["text"], data),
        client.app.state.calendar.today(),
        PANEL_565F,
        _assets(),
    )
    assert response.content == expected.preview_png
    assert {p: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()} == before


@pytest.mark.parametrize(
    "draft,field",
    [
        ({}, "content"),
        ({"title": "x" * 257}, "title"),
        ({"text": "private-marker\n" * 40}, "text"),
        ({"text": 0}, "text"),
        ({"img": "data:image/png;base64,?"}, "photo"),
        ({"img": "data:image/jpeg;base64,QUJD"}, "photo"),
        ({"img": "https://example.invalid/private-marker"}, "photo"),
        ({"password": "private-marker"}, "content"),
    ],
)
def test_invalid_draft_is_redacted(client, draft, field):
    response = client.post(URL, json=draft)
    assert response.status_code == 422
    assert response.json()["field"] == field
    assert "private-marker" not in response.text
    assert response.headers["cache-control"] == "no-store"


def test_endpoint_limits(client, monkeypatch):
    assert client.get(URL).status_code == 405
    assert client.post(URL, content=b"{}").status_code == 415
    assert (
        client.post(URL, headers={"Content-Type": "application/json"}, content=b"{").status_code
        == 422
    )
    monkeypatch.setattr("app.preview_api._MAX_BODY", 20)
    result = client.post(URL, json={"title": "x" * 20})
    assert result.status_code == 413


def test_missing_font(client, tmp_path, monkeypatch):
    monkeypatch.setenv("INK_RENDER_FONT", str(tmp_path / "private-marker.ttf"))
    response = client.post(URL, json={"title": "测试"})
    assert response.status_code == 503
    assert "private-marker" not in response.text
