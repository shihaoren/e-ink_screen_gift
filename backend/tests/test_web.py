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
        for url in ("/", "/wifi", "/wifi/"):
            page = client.get(url)
            assert page.text == "<title>wifi</title>"
            assert page.headers["cache-control"] == "no-store"
            assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
        assert client.get("/assets/app.js").text == "// test"
        assert client.get("/api/v1/health").status_code == 200
        assert client.get("/api/wifi/status").status_code == 503
        for url in ("/api/unknown", "/assets/missing", "/data/screen.sqlite3", "/.env"):
            assert client.get(url).status_code == 404


def test_api_without_web_build(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "WEB_DIR", tmp_path / "missing")
    with TestClient(main.create_app(Settings(tmp_path))) as client:
        assert client.get("/wifi").status_code == 503
        assert client.get("/assets/app.js").status_code == 404
        assert client.get("/api/v1/health").status_code == 200
