from fastapi.testclient import TestClient

from app import main
from app.config import Settings


def test_web_and_api_are_separate(tmp_path, monkeypatch):
    web = tmp_path / "web"
    assets = web / "assets"
    assets.mkdir(parents=True)
    (web / "index.html").write_text("<title>wifi</title>", encoding="utf-8")
    (assets / "app.js").write_text("// test", encoding="utf-8")
    monkeypatch.setattr(main, "WEB_DIR", web)
    with TestClient(main.create_app(Settings(tmp_path))) as client:
        for url in (
            "/",
            "/little",
            "/list",
            "/about",
            "/leaving",
            "/inkscreen",
            "/inkscreen/edit",
            "/inkscreen/preview",
            "/inkscreen/wifi",
            "/wifi",
            "/wifi/",
        ):
            page = client.get(url)
            assert page.text == "<title>wifi</title>"
            assert page.headers["cache-control"] == "no-store"
            assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
        assert client.get("/assets/app.js").text == "// test"
        assert client.get("/api/v1/health").status_code == 200
        assert client.get("/api/wifi/status").status_code == 503
        for url in (
            "/inkscreen/missing",
            "/api/unknown",
            "/assets/missing",
            "/data/screen.sqlite3",
            "/.env",
        ):
            assert client.get(url).status_code == 404


def test_api_without_web_build(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "WEB_DIR", tmp_path / "missing")
    with TestClient(main.create_app(Settings(tmp_path))) as client:
        assert client.get("/wifi").status_code == 503
        assert client.get("/assets/app.js").status_code == 404
        assert client.get("/api/v1/health").status_code == 200


def test_private_images_only_for_local_startup(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "LOCAL_PUBLIC", tmp_path)
    monkeypatch.delenv("INK_LOCAL_MEDIA", raising=False)
    image = tmp_path / main.LOCAL_MEDIA["left"]
    image.parent.mkdir()
    image.write_bytes(b"test fixture")
    app = main.create_app(Settings(tmp_path))
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 1234)) as client:
        assert client.get("/local-media/left").status_code == 204
        monkeypatch.setenv("INK_LOCAL_MEDIA", "1")
        response = client.get("/local-media/left")
        assert response.content == b"test fixture"
        assert response.headers["cache-control"] == "no-store"
        assert client.get("/local-media/left", headers={"Host": "example.org"}).status_code == 204
        assert client.get("/local-media/right").status_code == 204
        assert client.get("/local-media/other").status_code == 404
    with TestClient(app, base_url="http://localhost", client=("192.0.2.1", 1234)) as remote:
        assert remote.get("/local-media/left").status_code == 204
