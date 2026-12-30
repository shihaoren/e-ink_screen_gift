"""在 backend 下运行 python -m tests.simulate_esp32。只使用临时目录和进程内 HTTP。"""

import base64
import secrets
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from time import time
from zlib import crc32

from fastapi.testclient import TestClient
from PIL import Image

from app.config import Settings
from app.main import create_app

API = "/api/v1"
# 模拟固件编译时配置，独立于服务端规格与编解码逻辑。
PANEL = {
    "model": "5in65f",
    "width": 600,
    "height": 448,
    "rotation": 90,
    "encoding": "7color-4bpp-msb",
    "row_bytes": 300,
    "frame_bytes": 134400,
}
GUARD = 180


def isolated_settings(directory: Path) -> Settings:
    return Settings(
        directory,
        calendar_file=directory / "absent.yml",
        publish_web_token=secrets.token_urlsafe(32),
        publish_device_token=secrets.token_urlsafe(32),
    )


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_picture() -> dict:
    buffer = BytesIO()
    image = Image.new("RGB", (160, 100), "orange")
    image.paste("blue", (0, 0, 55, 65))
    image.paste("green", (70, 30, 150, 95))
    image.save(buffer, format="PNG")
    return {
        "title": "七色相框",
        "text": "今天也要开心",
        "img": "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode(),
    }


def compare_pixels(png: bytes, frame: bytes) -> None:
    pixels = bytearray()
    for value in frame:
        pixels.extend((value >> 4, value & 15))
    with Image.open(BytesIO(png)) as preview:
        assert preview.mode == "P"
        assert preview.size == (448, 600)
        assert preview.transpose(Image.Transpose.ROTATE_90).tobytes() == pixels


@dataclass
class Nvs:
    screen: str = "unknown"
    applied: str | None = None
    in_progress: dict | None = None
    pending: dict | None = None
    stopped: bool = False


class SimulatedESP32:
    """只通过 HTTP 与服务交互。Nvs 在模拟重启间保留，时钟和帧缓存随重启清空。"""

    def __init__(self, client: TestClient, token: str, nvs: Nvs | None = None):
        self.client = client
        self.headers = auth(token)
        self.nvs = nvs or Nvs()
        self.now = 0
        self.ready_at = GUARD
        self.initializations = 0
        self.downloads = 0
        self.trace = []
        self.frame = b""
        self.task = None
        self.seq = 0
        if self.nvs.in_progress:
            self.nvs.pending = self.nvs.in_progress | {"status": "unknown", "reason": "power_loss"}
            self.nvs.in_progress = None
            self.nvs.stopped = True
            self.nvs.screen, self.nvs.applied = "unknown", None

    def check(self):
        assert not self.nvs.pending and not self.nvs.in_progress
        response = self.client.post(
            API + "/device/check",
            headers=self.headers,
            json={
                "protocol": 1,
                "panel": PANEL,
                "screen": self.nvs.screen,
                "applied_frame_id": self.nvs.applied,
            },
        )
        if response.status_code == 204:
            self.task = None
            return None
        response.raise_for_status()
        task = response.json()
        assert task["protocol"] == 1 and task["panel"] == PANEL
        self.seq = task["next_seq"] - 1
        self.task = task
        self.frame = b""
        return task

    def event(self, status: str, **extra) -> dict:
        self.seq += 1
        return {k: self.task[k] for k in ("revision", "frame_id", "attempt_id")} | {
            "seq": self.seq,
            "status": status,
            **extra,
        }

    def send(self, event: dict) -> int:
        response = self.client.post(API + "/device/reports", headers=self.headers, json=event)
        if response.status_code == 204:
            self.trace.append(event["status"])
        return response.status_code

    def flush(self) -> None:
        if self.nvs.pending:
            if self.send(self.nvs.pending) == 204:
                self.nvs.pending = None
            else:
                raise RuntimeError("回传失败，保留待发送事件")

    def download(self, corrupt=None) -> bool:
        if self.task["status"] not in ("waiting_refresh", "starting"):
            assert self.send(self.event("downloading")) == 204
        url = API + "/device/frames/" + self.task["frame_id"]
        for _ in range(3):
            self.downloads += 1
            response = self.client.get(url, headers=self.headers, follow_redirects=False)
            if response.status_code == 404:
                return False  # 重新检查目标
            if (
                response.status_code != 200
                or response.headers.get("content-encoding", "identity") != "identity"
                or "transfer-encoding" in response.headers
                or response.headers.get("content-type") != "application/octet-stream"
            ):
                reason = "download_error"
                continue
            data = response.content if corrupt is None else corrupt(response.content)
            if (
                response.headers.get("content-length") != str(PANEL["frame_bytes"])
                or len(data) != PANEL["frame_bytes"]
            ):
                reason = "length_mismatch"
            elif any((byte >> 4) > 6 or (byte & 15) > 6 for byte in data):
                reason = "invalid_color"
            elif crc32(data) != self.task["crc32"]:
                reason = "crc_mismatch"
            else:
                self.frame = data
                return True
        self.nvs.pending = self.event("failed", reason=reason)
        self.flush()
        return False

    def start(self) -> bool:
        assert self.task and self.frame and not self.nvs.stopped
        assert not self.nvs.pending and not self.nvs.in_progress
        actual = crc32(self.frame)
        assert actual == self.task["crc32"]
        if self.now < self.ready_at:
            assert (
                self.send(
                    self.event(
                        "waiting_refresh", crc32=actual, remaining_seconds=self.ready_at - self.now
                    )
                )
                == 204
            )
            return False
        if self.send(self.event("starting", crc32=actual)) != 204:
            return False
        # 模拟持久化执行标记，再允许驱动初始化。
        self.nvs.in_progress = self.event("completed", crc32=actual)
        self.initializations += 1
        return True

    def finish(self, *, offline=False, busy_timeout=False):
        assert self.nvs.in_progress
        self.now += 33
        self.ready_at = self.now + GUARD
        result = self.nvs.in_progress
        if busy_timeout:
            result = result | {"status": "failed", "reason": "busy_timeout"}
            self.nvs.screen, self.nvs.applied = "unknown", None
            self.nvs.stopped = True
        else:
            result["completed_at"] = int(time())
            self.nvs.screen, self.nvs.applied = "calendar", result["frame_id"]
        self.nvs.pending, self.nvs.in_progress = result, None
        if not offline:
            self.flush()

    def cycle(self, *, offline=False) -> None:
        self.flush()
        if self.nvs.stopped or not self.check():
            return
        if self.task["status"] == "starting":
            # 已签发许可，但设备没有可补报的持久结果，不能盲目二次刷屏。
            self.nvs.pending = self.event("unknown", reason="power_loss")
            self.nvs.stopped = True
            self.nvs.screen, self.nvs.applied = "unknown", None
            self.flush()
            return
        if self.nvs.screen == "calendar" and self.nvs.applied == self.task["frame_id"]:
            self.nvs.pending = self.event("unchanged", crc32=self.task["crc32"])
            self.flush()
            return
        if not self.download():
            return
        if self.now < self.ready_at:
            assert not self.start()
            self.now = self.ready_at
        if self.start():
            self.finish(offline=offline)


def main():
    with TemporaryDirectory() as directory:
        settings = isolated_settings(Path(directory))
        web = auth(settings.publish_web_token)
        with TestClient(create_app(settings)) as client:
            preview = client.post(API + "/preview", headers=web, json=test_picture())
            preview.raise_for_status()
            published = client.post(
                API + "/publications",
                headers=web | {"Idempotency-Key": secrets.token_hex(16)},
                json={"preview_id": preview.headers["X-Preview-Id"]},
            )
            assert published.status_code == 202
            print("PNG -> queued", published.json()["revision"])
            esp = SimulatedESP32(client, settings.publish_device_token)
            esp.cycle(offline=True)
            compare_pixels(preview.content, esp.frame)
            assert esp.initializations == 1
            status = client.get(API + "/publications/latest", headers=web).json()
            assert status["status"] == "starting"
            print(" -> ".join(esp.trace), f"| {len(esp.frame)} bytes | 268800 pixels OK")
        # 服务、设备都重启，已完成但丢失的回执必须只补报一次。
        with TestClient(create_app(settings)) as client:
            reboot = SimulatedESP32(client, settings.publish_device_token, esp.nvs)
            reboot.cycle()
            status = client.get(API + "/publications/latest", headers=web).json()
            assert status["status"] == "completed" and reboot.initializations == 0
            assert status["last_success_revision"] == published.json()["revision"]
            print("restart -> completed | 1 simulated refresh, 0 repeat refreshes")


if __name__ == "__main__":
    main()
