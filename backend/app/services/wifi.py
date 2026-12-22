import asyncio
import re
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from time import monotonic, time

from ..config import Settings

MAX_ID = 2**32 - 1
POLL_WINDOW = 25
QUEUE_TTL = 120
TRIAL_TTL = 60


def valid_text(value: str, minimum: int, maximum: int) -> bool:
    try:
        return "\0" not in value and minimum <= len(value.encode("utf-8")) <= maximum
    except UnicodeEncodeError:
        return False


@dataclass(frozen=True)
class PendingWifi:
    id: int
    ssid: str = field(repr=False)
    password: str = field(repr=False)
    expires_at: float


class WifiConflict(Exception):
    pass


class WifiProvisioning:
    def __init__(self, database: Path):
        self.database_uri = database.resolve().as_uri() + "?mode=rw"
        self.lock = Lock()
        self.pending: PendingWifi | None = None
        self.last_poll: float | None = None
        with self.transaction() as db:
            # 单台设备。只保存编号、状态、原因和期限。
            db.execute("""
                CREATE TABLE IF NOT EXISTS wifi_provisioning (
                    slot INTEGER PRIMARY KEY CHECK (slot = 1),
                    id INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    reason TEXT NOT NULL DEFAULT '',
                    deadline REAL NOT NULL
                )
            """)

    @classmethod
    def from_settings(cls, settings: Settings) -> "WifiProvisioning | None":
        web, device = settings.wifi_web_token, settings.wifi_device_token
        if not web and not device and not settings.wifi_hotspot_ssid:
            return None
        if (
            web == device
            or not all(re.fullmatch(r"[A-Za-z0-9._~-]{32,256}", token) for token in (web, device))
            or not valid_text(settings.wifi_hotspot_ssid, 1, 32)
        ):
            raise ValueError("配网需要两个不同的有效令牌和有效的引导热点名称")
        return cls(settings.database)

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with self.lock, closing(sqlite3.connect(self.database_uri, uri=True)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            yield db

    def discard_expired(self) -> None:
        if self.pending and monotonic() >= self.pending.expires_at:
            self.pending = None

    async def clear_expired_configurations(self) -> None:
        while True:
            await asyncio.sleep(1)
            await asyncio.to_thread(self.clear_expired_under_lock)

    def clear_expired_under_lock(self) -> None:
        with self.lock:
            self.discard_expired()

    def accepting(self) -> bool:
        return self.last_poll is not None and monotonic() - self.last_poll < POLL_WINDOW

    def current_status(self, row: sqlite3.Row) -> str:
        self.discard_expired()
        status = row["status"]
        if status == "queued" and (self.pending is None or self.pending.id != row["id"]):
            return "expired"
        if status in ("delivered", "verifying") and time() >= row["deadline"]:
            return "expired"
        return status

    def status(self) -> dict:
        with self.transaction() as db:
            row = db.execute("SELECT * FROM wifi_provisioning WHERE slot = 1").fetchone()
            return {
                "id": row["id"] if row else None,
                "status": self.current_status(row) if row else "idle",
                "reason": row["reason"] if row else "",
                "device_waiting": self.accepting(),
            }

    def submit(self, ssid: str, password: str) -> int:
        with self.transaction() as db:
            row = db.execute("SELECT * FROM wifi_provisioning WHERE slot = 1").fetchone()
            if row and self.current_status(row) in ("delivered", "verifying"):
                raise WifiConflict("设备正在试连，请等待结果")
            if not self.accepting():
                raise WifiConflict("设备尚未进入配网，请先开启手机热点")
            revision = (row["id"] if row else 0) + 1
            if revision > MAX_ID:
                raise WifiConflict("配网编号已用尽")
            db.execute(
                "INSERT OR REPLACE INTO wifi_provisioning VALUES (1, ?, 'queued', '', 0)",
                (revision,),
            )
            db.commit()
            self.pending = PendingWifi(revision, ssid, password, monotonic() + QUEUE_TTL)
            return revision

    def pull(self) -> PendingWifi | None:
        with self.transaction() as db:
            self.last_poll = monotonic()
            self.discard_expired()
            config = self.pending
            if config:
                update = db.execute(
                    "UPDATE wifi_provisioning SET status = 'delivered', deadline = ? "
                    "WHERE slot = 1 AND id = ? AND status = 'queued'",
                    (time() + TRIAL_TTL, config.id),
                )
                db.commit()
                self.pending = None
                self.last_poll = None
                if update.rowcount == 1:
                    return config
            return None

    def report(self, revision: int, status: str, reason: str) -> None:
        with self.transaction() as db:
            row = db.execute("SELECT * FROM wifi_provisioning WHERE slot = 1").fetchone()
            same = row is not None and row["id"] == revision
            if status == "verifying":
                # ESP32 treats a 2xx here as permission to save the candidate in NVS.
                if not same or self.current_status(row) not in ("delivered", "verifying"):
                    raise WifiConflict("试连任务已失效")
            elif not same or row["status"] not in ("delivered", "verifying"):
                return  # Acknowledge stale/duplicate terminal reports.
            elif status == "connected" and row["status"] != "verifying":
                return
            db.execute(
                "UPDATE wifi_provisioning SET status = ?, reason = ? WHERE slot = 1",
                (status, reason),
            )
