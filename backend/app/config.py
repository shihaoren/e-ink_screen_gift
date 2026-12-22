import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    data_dir: Path

    @classmethod
    def from_env(cls) -> "Settings":
        # 相对路径始终以 backend 为起点，避免在另一个工作目录新建空库。
        location = Path(os.environ.get("INK_DATA_DIR") or "data").expanduser()
        return cls((BACKEND_DIR / location).resolve())

    @property
    def database(self) -> Path:
        return self.data_dir / "screen.sqlite3"
