"""待确认的预览只在内存中，已发布的原图与渲染结果按目录原子落盘。"""

import hashlib
import json
import os
import re
import secrets
import shutil
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Lock
from time import time

from ..rendering import Content, PanelProfile, RenderResult, Snapshot, verify_frame

PREVIEW_TTL = 900
CACHE_BYTES = 32 * 1024 * 1024
CHINA = timezone(timedelta(hours=8))


def panel_spec(profile: PanelProfile) -> dict:
    width, height = profile.native_size
    return {
        "model": profile.model,
        "width": width,
        "height": height,
        "rotation": profile.rotation,
        "encoding": "7color-4bpp-msb",
        "row_bytes": profile.row_bytes,
        "frame_bytes": profile.frame_bytes,
    }


def frame_id(profile: PanelProfile, data: bytes) -> str:
    digest = hashlib.sha256(json.dumps(panel_spec(profile), sort_keys=True).encode())
    digest.update(data)
    return digest.hexdigest()


@dataclass(frozen=True, repr=False)
class Preview:
    base_revision: int
    content: Content
    snapshot: Snapshot
    result: RenderResult
    expires_at: int

    @property
    def size(self) -> int:
        return (
            len(self.content.photo or b"")
            + len(self.result.preview_png)
            + self.result.frame_size
            + len(self.content.title.encode())
            + len(self.content.text.encode())
        )


class PreviewCache:
    def __init__(self):
        self.lock = Lock()
        self.entries: dict[str, Preview] = {}

    def expire(self) -> None:
        with self.lock:
            now = time()
            self.entries = {k: v for k, v in self.entries.items() if v.expires_at > now}

    def put(self, base: int, content: Content, day: Snapshot, result: RenderResult) -> dict:
        midnight = datetime.combine(day.day + timedelta(days=1), datetime.min.time(), CHINA)
        expires = min(int(time()) + PREVIEW_TTL, int(midnight.timestamp()))
        entry = Preview(base, content, day, result, expires)
        if entry.size > CACHE_BYTES:
            raise OSError("预览超过内存缓存上限")
        key = secrets.token_hex(16)
        self.expire()
        with self.lock:
            used = sum(item.size for item in self.entries.values())
            while self.entries and used + entry.size > CACHE_BYTES:
                used -= self.entries.pop(next(iter(self.entries))).size
            self.entries[key] = entry
        return {"X-Preview-Id": key, "X-Preview-Expires-At": str(expires)}

    def get(self, key: str) -> Preview | None:
        self.expire()
        with self.lock:
            return self.entries.get(key)

    def discard(self, key: str) -> None:
        with self.lock:
            self.entries.pop(key, None)


def save_bundle(root: Path, preview: Preview, profile: PanelProfile) -> str:
    result = preview.result
    verify_frame(result, profile)
    metadata = {
        "title": preview.content.title,
        "text": preview.content.text,
        "snapshot": asdict(preview.snapshot) | {"day": preview.snapshot.day.isoformat()},
        "panel": panel_spec(profile),
        "template": result.template_version,
        "crc32": result.crc32,
    }
    files = {
        "content.json": json.dumps(metadata, ensure_ascii=False).encode(),
        "preview.png": result.preview_png,
        "frame.bin": result.frame_bin,
    }
    if preview.content.photo:
        files["photo.original"] = preview.content.photo

    name = secrets.token_hex(16)
    pending = root / (name + ".pending")
    pending.mkdir(mode=0o700)
    try:
        (pending / ".uncommitted").touch(exist_ok=False)
        for filename, payload in files.items():
            path = pending / filename
            with path.open("xb") as stream:
                if stream.write(payload) != len(payload):
                    raise OSError("发布文件写入不完整")
                stream.flush()
                os.fsync(stream.fileno())
            if path.read_bytes() != payload:
                raise OSError("发布文件回读失败")
        pending.rename(root / name)
    except Exception:
        shutil.rmtree(pending, ignore_errors=True)
        raise
    return name


def collect_orphans(root: Path, referenced: set[str]) -> None:
    """仅单进程启动时清理旧的未引用产物，此时尚无下载。"""
    cutoff = time() - 86400
    for path in root.iterdir():
        if (
            re.fullmatch(r"[0-9a-f]{32}(\.pending)?", path.name)
            and path.name not in referenced
            and path.is_dir()
            and not path.is_symlink()
            and not path.is_junction()
            and (path / ".uncommitted").is_file()
            and path.stat().st_mtime < cutoff
        ):
            shutil.rmtree(path, ignore_errors=True)
