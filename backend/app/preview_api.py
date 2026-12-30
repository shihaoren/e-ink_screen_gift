"""匿名预览仅返回 PNG。发布者可在有效期内确认同一次绘图的结果。"""

import base64
import binascii
import json
import os
from collections import deque
from dataclasses import replace
from pathlib import Path
from threading import BoundedSemaphore
from time import monotonic

from fastapi import Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from .publish_api import publisher
from .rendering import PANEL_565F, Assets, Content, RenderError, render
from .rendering.photo import MAX_BYTES
from .services.calendar import CalendarService
from .services.publishing import Publishing

# 5 MiB 图片转为 Data URL 后的大小，另给文字与 JSON 转义留空间。
_MAX_BODY = 4 * ((MAX_BYTES + 2) // 3) + 64 * 1024
_HEADERS = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
_SLOTS = BoundedSemaphore(2)
_PER_MINUTE = 30


def _error(status: int, field: str, message: str) -> JSONResponse:
    return JSONResponse({"field": field, "message": message}, status_code=status, headers=_HEADERS)


def _assets() -> Assets:
    configured = os.getenv("INK_RENDER_FONT")
    if configured:
        return Assets(Path(configured))
    for path in (
        Path(os.getenv("WINDIR", "C:/Windows")) / "Fonts/msyh.ttc",
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/System/Library/Fonts/PingFang.ttc"),
    ):
        if path.is_file():
            return Assets(path)
    raise RenderError("font", "缺少中文字体")


def _draft(raw: bytearray) -> Content:
    try:
        payload = json.loads(raw)
    except (ValueError, RecursionError):
        raise RenderError("content", "无法读取草稿，请返回编辑。") from None
    if not isinstance(payload, dict) or payload.keys() - {"title", "text", "img"}:
        raise RenderError("content", "草稿格式不正确。")
    for key, limit in (("title", 256), ("text", 2048)):
        value = payload.get(key, "")
        if not isinstance(value, str) or len(value) > limit:
            raise RenderError(key, "请缩短内容后再试。")
        if any(0xD800 <= ord(c) <= 0xDFFF or c == "\x00" for c in value):
            raise RenderError(key, "包含无法显示的字符。")
    photo = None
    if "img" in payload:
        data = payload["img"]
        if not isinstance(data, str) or not data.startswith(
            ("data:image/jpeg;base64,", "data:image/png;base64,")
        ):
            raise RenderError("photo", "请重新选择 JPG 或 PNG 图片。")
        try:
            photo = base64.b64decode(data.split(",", 1)[1], validate=True)
        except (ValueError, binascii.Error):
            raise RenderError("photo", "照片读取失败，请重新选择。") from None
        if not photo or len(photo) > MAX_BYTES:
            raise RenderError("photo", "请选择不超过 5 MB 的照片。")
    content = Content(payload.get("title", ""), payload.get("text", ""), photo)
    if not photo and not content.title.strip() and not content.text.strip():
        raise RenderError("content", "先选一张照片，或写下标题、正文。")
    return content


def _render(
    raw: bytearray, calendar: CalendarService, service: Publishing | None, private: bool
) -> Response:
    content = _draft(raw)
    base = service.current() if service else 0
    snapshot = calendar.today()
    if not private:
        snapshot = replace(snapshot, special_name="", special_type="")
    result = render(content, snapshot, service.profile if service else PANEL_565F, _assets())
    headers = _HEADERS.copy()
    if service:
        headers.update(service.cache.put(base, content, snapshot, result))
    return Response(result.preview_png, media_type="image/png", headers=headers)


async def preview(request: Request) -> Response:
    service = publisher(request) if "authorization" in request.headers else None
    # 保留未启用发布时的本机预览体验。启用后私人提醒仅供已验证的发布者。
    loopback = {"localhost", "127.0.0.1", "::1"}
    private = service is not None or (
        request.app.state.publishing is None
        and request.client is not None
        and request.client.host in loopback
        and request.url.hostname in loopback
    )
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        return _error(415, "content", "请使用 JSON 提交草稿。")
    # 单进程内按匿名与发布者分别限流，避免匿名预览耗尽发布者的配额。
    if not hasattr(request.app.state, "preview_requests"):
        request.app.state.preview_requests = {False: deque(), True: deque()}
    requests = request.app.state.preview_requests[service is not None]
    now = monotonic()
    while requests and requests[0] <= now - 60:
        requests.popleft()
    if len(requests) >= _PER_MINUTE:
        return _error(429, "service", "预览过于频繁，请稍后再试。")
    requests.append(now)
    if not _SLOTS.acquire(blocking=False):
        return _error(503, "service", "暂时无法生成七色预览。")
    try:
        raw = bytearray()
        async for chunk in request.stream():
            if len(raw) + len(chunk) > _MAX_BODY:
                return _error(413, "photo", "请选择不超过 5 MB 的照片。")
            raw.extend(chunk)
        return await run_in_threadpool(_render, raw, request.app.state.calendar, service, private)
    except RenderError as error:
        if error.field in {"title", "text", "photo", "content"}:
            return _error(422, error.field, str(error))
        return _error(503, "service", "暂时无法生成七色预览。")
    finally:
        _SLOTS.release()
