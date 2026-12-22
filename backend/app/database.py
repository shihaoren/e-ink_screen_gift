import sqlite3
from contextlib import closing
from pathlib import Path


def initialize(path: Path) -> None:
    """首次启动写入 SQLite 文件头，不建业务表，不重置已有数据库。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db:
        db.execute("SELECT name FROM sqlite_schema LIMIT 1")
        if db.execute("PRAGMA page_count").fetchone()[0] == 0:
            db.execute("PRAGMA user_version = 0")


def read_version(path: Path) -> int:
    """只读探测，库丢失时由健康检查报告异常。"""
    uri = path.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=1)) as db:
        db.execute("SELECT name FROM sqlite_schema LIMIT 1")
        return db.execute("PRAGMA user_version").fetchone()[0]
