import sqlite3
from contextlib import closing

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_fresh_start(tmp_path, monkeypatch):
    directory = tmp_path / "空目录 with spaces"
    monkeypatch.setenv("INK_DATA_DIR", str(directory))
    app = create_app()
    path = directory / "screen.sqlite3"
    assert not path.exists()
    with TestClient(app) as client:
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "schema_version": 0}
        assert path.read_bytes().startswith(b"SQLite format 3")
        with closing(sqlite3.connect(path)) as db:
            assert db.execute("SELECT name FROM sqlite_schema").fetchall() == []
        assert set(app.openapi()["paths"]) == {"/api/v1/health"}


def test_restart_keeps_existing_database(tmp_path):
    settings = Settings(tmp_path)
    with closing(sqlite3.connect(settings.database)) as db:
        db.execute("CREATE TABLE sentinel (id INTEGER PRIMARY KEY)")
        db.execute("INSERT INTO sentinel VALUES (42)")
        db.execute("PRAGMA user_version = 7")
        db.commit()
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/v1/health").json()["schema_version"] == 7
    with closing(sqlite3.connect(settings.database)) as db:
        assert db.execute("SELECT id FROM sentinel").fetchone() == (42,)


def test_health_does_not_recreate_missing_database(tmp_path):
    settings = Settings(tmp_path)
    with TestClient(create_app(settings)) as client:
        settings.database.rename(tmp_path / "backup.sqlite3")
        assert client.get("/api/v1/health").status_code == 503
        assert not settings.database.exists()
