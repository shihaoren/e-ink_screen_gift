"""发布者和相框使用独立凭据。输入错误不回显请求内容。"""

import re
import sqlite3
from collections.abc import Callable
from hmac import compare_digest
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import Field, ValidationError

from .rendering import RenderError
from .services.publishing import (
    FRAME_PATTERN,
    Check,
    PublishError,
    Publishing,
    Report,
    StrictBody,
)


class PublishRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            try:
                response = await handler(request)
            except PublishError as exc:
                response = JSONResponse({"detail": str(exc)}, status_code=exc.status)
            except (sqlite3.Error, OSError, RenderError):
                response = JSONResponse({"detail": "发布存储暂不可用"}, status_code=503)
            except RequestValidationError:
                response = JSONResponse({"detail": "路径参数无效"}, status_code=422)
            except HTTPException as exc:
                response = JSONResponse(
                    {"detail": exc.detail}, status_code=exc.status_code, headers=exc.headers
                )
            response.headers["Cache-Control"] = "no-store"
            response.headers["X-Content-Type-Options"] = "nosniff"
            return response

        return handle


router = APIRouter(route_class=PublishRoute, tags=["相框发布"])


def _authorize(request: Request, expected: str) -> Publishing:
    service = request.app.state.publishing
    if service is None:
        raise HTTPException(503, "发布未启用")
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if (
        scheme.lower() != "bearer"
        or len(request.headers.getlist("authorization")) != 1
        or not compare_digest(token.encode(), expected.encode())
    ):
        raise HTTPException(401, "发布令牌无效", headers={"WWW-Authenticate": "Bearer"})
    return service


def publisher(request: Request) -> Publishing:
    return _authorize(request, request.app.state.settings.publish_web_token)


def device(request: Request) -> Publishing:
    return _authorize(request, request.app.state.settings.publish_device_token)


def idempotency_key(request: Request) -> str:
    values = request.headers.getlist("idempotency-key")
    if len(values) != 1 or not re.fullmatch(r"[A-Za-z0-9._~-]{1,128}", values[0]):
        raise HTTPException(422, "请提供有效的 Idempotency-Key")
    return values[0]


def body[Model: StrictBody](model: type[Model]) -> Callable:
    async def parse(request: Request) -> Model:
        if (
            request.headers.get("content-type", "").split(";")[0].strip().lower()
            != "application/json"
        ):
            raise HTTPException(415, "请发送 JSON")
        payload = bytearray()
        async for chunk in request.stream():
            if len(payload) + len(chunk) > 4096:
                raise HTTPException(413, "请求体过大")
            payload.extend(chunk)
        try:
            return model.model_validate_json(payload)
        except ValidationError:
            raise HTTPException(422, "发布请求格式无效") from None

    return parse


class Confirmation(StrictBody):
    preview_id: str = Field(pattern=r"^[a-f0-9]{32}$")


Web = Annotated[Publishing, Depends(publisher)]
Device = Annotated[Publishing, Depends(device)]
Key = Annotated[str, Depends(idempotency_key)]
Revision = Annotated[int, Path(gt=0, le=2**63 - 1)]


@router.post("/publications", status_code=202)
def publish(
    service: Web, key: Key, data: Annotated[Confirmation, Depends(body(Confirmation))]
) -> dict:
    return service.publish(data.preview_id, key)


@router.get("/publications/latest")
def latest(service: Web) -> dict:
    return service.status()


@router.get("/publications/{revision}")
def status(service: Web, revision: Revision) -> dict:
    return service.status(revision)


@router.post("/publications/{revision}/retry", status_code=202)
def retry(service: Web, revision: Revision, key: Key) -> dict:
    return service.retry(revision, key)


@router.post("/device/check")
def check(service: Device, data: Annotated[Check, Depends(body(Check))]) -> Response:
    manifest = service.check(data)
    return JSONResponse(manifest) if manifest else Response(status_code=204)


@router.get("/device/frames/{frame_id}")
def frame(service: Device, frame_id: Annotated[str, Path(pattern=FRAME_PATTERN)]) -> Response:
    return Response(service.download(frame_id), media_type="application/octet-stream")


@router.post("/device/reports", status_code=204)
def report(service: Device, data: Annotated[Report, Depends(body(Report))]) -> Response:
    service.report(data)
    return Response(status_code=204)
