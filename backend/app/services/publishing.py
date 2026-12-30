"""单台相框。最新提交即目标，执行记录与上次成功的物理刷新分别保存。"""

import json
import re
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager, suppress
from threading import Lock
from time import time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from ..config import Settings
from ..rendering import PANEL_565F, PanelProfile
from .publication_files import PreviewCache, collect_orphans, frame_id, panel_spec, save_bundle

PROTOCOL = 1
RETRYABLE = {"download_error", "length_mismatch", "crc_mismatch", "invalid_color", "storage_error"}
PENDING = ("queued", "downloading", "waiting_refresh")
MAX_SEQ = 2**32 - 1
FRAME_PATTERN = r"^[a-f0-9]{64}$"


class StrictBody(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Panel(StrictBody):
    model: str
    width: int
    height: int
    rotation: int
    encoding: str
    row_bytes: int
    frame_bytes: int


class Check(StrictBody):
    protocol: int
    panel: Panel
    screen: Literal["calendar", "guide", "unknown"]
    applied_frame_id: str | None = Field(default=None, pattern=FRAME_PATTERN)


class Report(StrictBody):
    revision: int = Field(gt=0, le=2**63 - 1)
    attempt_id: int = Field(gt=0, le=2**63 - 1)
    frame_id: str = Field(pattern=FRAME_PATTERN)
    seq: int = Field(gt=0, le=MAX_SEQ)
    status: Literal[
        "downloading", "waiting_refresh", "starting", "completed", "unchanged", "failed", "unknown"
    ]
    crc32: int | None = Field(default=None, ge=0, le=MAX_SEQ)
    remaining_seconds: int = Field(default=0, ge=0, le=86400)
    completed_at: int | None = Field(default=None, gt=0, le=2**63 - 1)
    reason: Literal[
        "",
        "download_error",
        "length_mismatch",
        "crc_mismatch",
        "invalid_color",
        "storage_error",
        "send_error",
        "busy_timeout",
        "power_loss",
    ] = ""


class PublishError(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        super().__init__(message)


_SCHEMA = """
CREATE TABLE IF NOT EXISTS publications (
    revision INTEGER PRIMARY KEY,
    preview_id TEXT NOT NULL UNIQUE,
    bundle TEXT NOT NULL UNIQUE,
    frame_id TEXT NOT NULL,
    panel TEXT NOT NULL,
    crc32 INTEGER NOT NULL,
    created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS publish_attempts (
    attempt_id INTEGER PRIMARY KEY,
    revision INTEGER NOT NULL REFERENCES publications,
    status TEXT NOT NULL DEFAULT 'queued',
    seq INTEGER NOT NULL DEFAULT 0,
    reason TEXT NOT NULL DEFAULT '',
    wait_until INTEGER NOT NULL DEFAULT 0,
    updated_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS attempt_revision ON publish_attempts(revision, attempt_id);
CREATE UNIQUE INDEX IF NOT EXISTS single_refresh ON publish_attempts(status) WHERE status='starting';
CREATE TABLE IF NOT EXISTS publish_keys (
    key TEXT PRIMARY KEY,
    operation TEXT NOT NULL,
    attempt_id INTEGER NOT NULL REFERENCES publish_attempts
);
CREATE TABLE IF NOT EXISTS display_state (
    slot INTEGER PRIMARY KEY CHECK (slot = 1),
    last_seen INTEGER,
    screen TEXT NOT NULL DEFAULT 'unknown',
    applied_frame_id TEXT,
    last_success_at INTEGER,
    last_success_revision INTEGER,
    last_success_frame_id TEXT,
    blocked_reason TEXT NOT NULL DEFAULT '',
    blocked_attempt_id INTEGER REFERENCES publish_attempts
);
INSERT OR IGNORE INTO display_state(slot) VALUES(1);
"""
_JOIN = "SELECT p.*, a.* FROM publications p JOIN publish_attempts a USING (revision)"


def _current(db: sqlite3.Connection) -> int:
    return db.execute("SELECT COALESCE(MAX(revision), 0) FROM publications").fetchone()[0]


def _attempt(db: sqlite3.Connection, revision: int) -> sqlite3.Row:
    row = db.execute(
        _JOIN + " WHERE p.revision = ? ORDER BY attempt_id DESC LIMIT 1", (revision,)
    ).fetchone()
    if row is None:
        raise PublishError(404, "发布版本不存在")
    return row


def _display(db: sqlite3.Connection) -> sqlite3.Row:
    return db.execute("SELECT * FROM display_state WHERE slot=1").fetchone()


def _new_attempt(db: sqlite3.Connection, revision: int) -> int:
    return db.execute(
        "INSERT INTO publish_attempts(revision,updated_at) VALUES (?,?)", (revision, int(time()))
    ).lastrowid


def _accepted(revision: int, attempt: int) -> dict:
    return {"revision": revision, "attempt_id": attempt, "status": "queued"}


def _replay(db: sqlite3.Connection, key: str, operation: str) -> dict | None:
    match = db.execute(
        "SELECT operation, revision, attempt_id FROM publish_keys "
        "JOIN publish_attempts USING(attempt_id) WHERE key=?",
        (key,),
    ).fetchone()
    if match:
        if match["operation"] != operation:
            raise PublishError(409, "幂等键已用于其他请求")
        return _accepted(match["revision"], match["attempt_id"])
    return None


def _remember(
    db: sqlite3.Connection, key: str, operation: str, revision: int, attempt: int
) -> dict:
    db.execute("INSERT INTO publish_keys VALUES (?,?,?)", (key, operation, attempt))
    return _accepted(revision, attempt)


class Publishing:
    def __init__(self, settings: Settings, profile: PanelProfile = PANEL_565F):
        self.uri = settings.database.resolve().as_uri() + "?mode=rw"
        self.root = settings.data_dir / "publications"
        self.root.mkdir(mode=0o700, exist_ok=True)
        self.profile = profile
        self.cache = PreviewCache()
        self.publish_lock = Lock()
        with closing(sqlite3.connect(self.uri, uri=True)) as db:
            db.executescript(_SCHEMA)
            bundles = {row[0] for row in db.execute("SELECT bundle FROM publications")}
        collect_orphans(self.root, bundles)

    @classmethod
    def from_settings(cls, settings: Settings) -> "Publishing | None":
        tokens = (settings.publish_web_token, settings.publish_device_token)
        if not any(tokens):
            return None
        if (
            len(set(tokens)) != 2
            or set(tokens).intersection({settings.wifi_web_token, settings.wifi_device_token})
            or not all(re.fullmatch(r"[A-Za-z0-9._~-]{32,256}", t) for t in tokens)
        ):
            raise ValueError("发布需要两个不同的有效令牌，且不得复用配网令牌")
        return cls(settings)

    @contextmanager
    def transaction(self, *, write: bool = False) -> Iterator[sqlite3.Connection]:
        with closing(sqlite3.connect(self.uri, uri=True)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db

    def current(self) -> int:
        with self.transaction() as db:
            return _current(db)

    def publish(self, preview_id: str, key: str) -> dict:
        operation = "publish:" + preview_id
        # 仅串行化发布。写文件期间设备仍能下载上一个版本和回传状态。
        with self.publish_lock:
            with self.transaction(write=True) as db:
                if replay := _replay(db, key, operation):
                    return replay
                existing = db.execute(
                    _JOIN + " WHERE preview_id=? ORDER BY attempt_id LIMIT 1", (preview_id,)
                ).fetchone()
                if existing:
                    return _remember(
                        db, key, operation, existing["revision"], existing["attempt_id"]
                    )
                entry = self.cache.get(preview_id)
                if entry is None:
                    raise PublishError(410, "预览已失效，请重新生成")
                if entry.base_revision != _current(db) or entry.result.profile != self.profile:
                    raise PublishError(409, "目标已变化，请重新预览")

            bundle = save_bundle(self.root, entry, self.profile)
            with self.transaction(write=True) as db:
                if entry.expires_at <= time():
                    raise PublishError(410, "预览已失效，请重新生成")
                if entry.base_revision != _current(db) or entry.result.profile != self.profile:
                    raise PublishError(409, "目标已变化，请重新预览")
                now = int(time())
                db.execute(
                    "UPDATE publish_attempts SET status='superseded', updated_at=?, wait_until=0 "
                    "WHERE revision=? AND status IN ('queued','downloading','waiting_refresh')",
                    (now, entry.base_revision),
                )
                revision = db.execute(
                    "INSERT INTO publications(preview_id,bundle,frame_id,panel,crc32,created_at) "
                    "VALUES (?,?,?,?,?,?)",
                    (
                        preview_id,
                        bundle,
                        frame_id(self.profile, entry.result.frame_bin),
                        json.dumps(panel_spec(self.profile)),
                        entry.result.crc32,
                        now,
                    ),
                ).lastrowid
                response = _remember(db, key, operation, revision, _new_attempt(db, revision))
            # SQLite 提交成功才撤销清理标记。标记移除失败不影响已发布版本。
            with suppress(OSError):
                (self.root / bundle / ".uncommitted").unlink()
            self.cache.discard(preview_id)
            return response

    def retry(self, revision: int, key: str) -> dict:
        operation = f"retry:{revision}"
        with self.transaction(write=True) as db:
            if replay := _replay(db, key, operation):
                return replay
            row = _attempt(db, revision)
            if not self._retryable(row, _current(db), _display(db)):
                raise PublishError(409, "该版本不可重试")
            return _remember(db, key, operation, revision, _new_attempt(db, revision))

    def resume_after_inspection(self, checked_attempt: int) -> None:
        """只供本机维护，旧的检查记录不得解除另一次停机。"""
        with self.transaction(write=True) as db:
            if _display(db)["blocked_attempt_id"] != checked_attempt:
                raise PublishError(409, "执行编号与当前停机记录不匹配")
            db.execute(
                "UPDATE display_state SET blocked_reason='',blocked_attempt_id=NULL WHERE slot=1"
            )
            current = _current(db)
            if _attempt(db, current)["attempt_id"] == checked_attempt:
                _new_attempt(db, current)

    @staticmethod
    def _retryable(row: sqlite3.Row, current: int, device: sqlite3.Row) -> bool:
        return (
            row["revision"] == current
            and row["status"] == "failed"
            and row["reason"] in RETRYABLE
            and not device["blocked_reason"]
        )

    def status(self, revision: int | None = None) -> dict:
        with self.transaction() as db:
            current = _current(db)
            device = _display(db)
            info = dict(device)
            del info["slot"]
            info["target_revision"] = current or None
            if not current and revision is None:
                return info | {"revision": None, "status": "idle", "can_retry": False}
            row = _attempt(db, revision or current)
            return (
                info
                | {
                    field: row[field]
                    for field in (
                        "revision",
                        "frame_id",
                        "attempt_id",
                        "status",
                        "reason",
                        "created_at",
                        "updated_at",
                    )
                }
                | {
                    "remaining_seconds": max(0, row["wait_until"] - int(time())),
                    "can_retry": self._retryable(row, current, device),
                }
            )

    def _match_panel(self, row: sqlite3.Row) -> None:
        if json.loads(row["panel"]) != panel_spec(self.profile):
            raise PublishError(409, "面板配置已改变，请重新预览发布")

    def check(self, value: Check) -> dict | None:
        panel = panel_spec(self.profile)
        if value.protocol != PROTOCOL or value.panel.model_dump() != panel:
            raise PublishError(409, "设备协议或面板不匹配")
        if (value.screen == "calendar") != bool(value.applied_frame_id):
            raise PublishError(422, "当前画面与帧编号不匹配")
        with self.transaction(write=True) as db:
            db.execute(
                "UPDATE display_state SET last_seen=?, screen=?, applied_frame_id=? WHERE slot=1",
                (int(time()), value.screen, value.applied_frame_id),
            )
            current = _current(db)
            if not current or _display(db)["blocked_reason"]:
                return None
            # 有未结清的许可时，设备必须先补报该次执行结果。
            row = db.execute(_JOIN + " WHERE status='starting'").fetchone() or _attempt(db, current)
            self._match_panel(row)
            if row["status"] in ("completed", "unchanged"):
                # 引导图会覆盖已显示的帧，恢复家庭网络后需要重新显示日历。
                if value.screen != "guide":
                    return None
                _new_attempt(db, current)
                row = _attempt(db, current)
            if row["status"] not in (*PENDING, "starting"):
                return None
            return {
                "protocol": PROTOCOL,
                "panel": panel,
                "revision": row["revision"],
                "attempt_id": row["attempt_id"],
                "frame_id": row["frame_id"],
                "crc32": row["crc32"],
                "status": row["status"],
                "next_seq": row["seq"] + 1,
            }

    def download(self, requested: str) -> bytes:
        with self.transaction() as db:
            row = _attempt(db, _current(db))
            if row["frame_id"] != requested or _display(db)["blocked_reason"]:
                raise PublishError(404, "帧不可用，请重新检查")
            self._match_panel(row)
        with (self.root / row["bundle"] / "frame.bin").open("rb") as stream:
            data = stream.read(self.profile.frame_bytes + 1)
        if len(data) != self.profile.frame_bytes or frame_id(self.profile, data) != requested:
            raise PublishError(503, "存储的帧校验失败")
        return data

    def report(self, value: Report) -> None:
        now = int(time())
        status = value.status
        with self.transaction(write=True) as db:
            row = db.execute(
                _JOIN + " WHERE attempt_id=? AND p.revision=? AND frame_id=?",
                (value.attempt_id, value.revision, value.frame_id),
            ).fetchone()
            if not row:
                raise PublishError(409, "执行编号与版本或帧不匹配")
            old = row["status"]
            device = _display(db)
            if status == "starting":
                # 此处的 204 会授权硬件开始动作，旧许可即便原样重传也须重查。
                self._match_panel(row)
                if (
                    value.revision != _current(db)
                    or device["blocked_reason"]
                    or old not in (*PENDING, "starting")
                    or value.seq < row["seq"]
                    or (value.seq == row["seq"] and old != "starting")
                    or (old == "starting" and value.seq != row["seq"])
                    or db.execute(
                        "SELECT 1 FROM publish_attempts WHERE status='starting' AND attempt_id<>?",
                        (value.attempt_id,),
                    ).fetchone()
                ):
                    raise PublishError(409, "刷新许可已失效")
            db.execute("UPDATE display_state SET last_seen=? WHERE slot=1", (now,))
            if old not in (*PENDING, "starting") or value.seq <= row["seq"]:
                if status == "starting" and value.crc32 != row["crc32"]:
                    raise PublishError(409, "帧校验不匹配")
                return
            self._validate_report(value, row, device)
            db.execute(
                "UPDATE publish_attempts SET seq=?,status=?,reason=?,wait_until=?,updated_at=? "
                "WHERE attempt_id=?",
                (
                    value.seq,
                    status,
                    value.reason,
                    now + value.remaining_seconds,
                    now,
                    value.attempt_id,
                ),
            )
            if value.revision < (device["last_success_revision"] or 0):
                return
            if status == "completed":
                db.execute(
                    "UPDATE display_state SET screen='calendar',applied_frame_id=?,"
                    "last_success_at=?,last_success_revision=?,last_success_frame_id=? "
                    "WHERE slot=1",
                    (value.frame_id, value.completed_at or now, value.revision, value.frame_id),
                )
            elif status == "unknown" or value.reason in ("busy_timeout", "send_error"):
                db.execute(
                    "UPDATE display_state SET screen='unknown',applied_frame_id=NULL,"
                    "blocked_reason=?,blocked_attempt_id=? WHERE slot=1",
                    (value.reason, value.attempt_id),
                )

    @staticmethod
    def _validate_report(value: Report, row: sqlite3.Row, device: sqlite3.Row) -> None:
        status, old = value.status, row["status"]
        if (
            (status == "unknown") != (value.reason == "power_loss")
            or (status in ("unknown", "failed")) != bool(value.reason)
            or (status != "waiting_refresh" and value.remaining_seconds)
            or (value.completed_at is not None and (
                status != "completed" or value.completed_at > time() + 60
                or value.completed_at < row["created_at"] - 60
            ))
        ):
            raise PublishError(422, "回报字段与阶段不匹配")
        if status in ("waiting_refresh", "starting", "completed", "unchanged"):
            if value.crc32 != row["crc32"]:
                raise PublishError(409, "帧校验不匹配")
        if status in ("completed", "unknown") or value.reason in ("send_error", "busy_timeout"):
            if old != "starting":
                raise PublishError(409, "设备尚未获得刷新许可")
        elif old == "starting" and status != "starting" and value.reason != "storage_error":
            raise PublishError(409, "已获许可，等待执行结果")
        if status == "unchanged" and (
            device["screen"] != "calendar"
            or device["applied_frame_id"] != value.frame_id
            or device["last_success_frame_id"] != value.frame_id
        ):
            raise PublishError(409, "未确认相框正在显示同一帧")
        if old == "waiting_refresh" and status == "downloading":
            raise PublishError(409, "帧已校验")
