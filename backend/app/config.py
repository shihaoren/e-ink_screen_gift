import os
from dataclasses import dataclass, field
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    wifi_web_token: str = field(default="", repr=False)
    wifi_device_token: str = field(default="", repr=False)
    wifi_hotspot_ssid: str = field(default="", repr=False)

    @classmethod
    def from_env(cls) -> "Settings":
        # 相对路径始终以 backend 为起点，避免在另一个工作目录新建空库。
        location = Path(os.environ.get("INK_DATA_DIR") or "data").expanduser()
        return cls(
            (BACKEND_DIR / location).resolve(),
            wifi_web_token=os.environ.get("INK_WIFI_WEB_TOKEN", ""),
            wifi_device_token=os.environ.get("INK_WIFI_DEVICE_TOKEN", ""),
            wifi_hotspot_ssid=os.environ.get("INK_WIFI_HOTSPOT_SSID", ""),
        )

    @property
    def database(self) -> Path:
        return self.data_dir / "screen.sqlite3"
