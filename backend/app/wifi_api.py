import sqlite3
from collections.abc import Callable
from hmac import compare_digest
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError

from .services.wifi import MAX_ID, WifiConflict, WifiProvisioning, valid_text


class WifiRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            try:
                response = await handler(request)
            except WifiConflict as exc:
                response = JSONResponse({"detail": str(exc)}, status_code=409)
            except sqlite3.Error:
                response = JSONResponse({"detail": "配网状态暂不可用"}, status_code=503)
            except HTTPException as exc:
                response = JSONResponse(
                    {"detail": exc.detail}, status_code=exc.status_code, headers=exc.headers
                )
            response.headers["Cache-Control"] = "no-store"
            return response

        return handle


router = APIRouter(prefix="/api/wifi", route_class=WifiRoute, tags=["配网"])


def require_role(role: Literal["web", "device"]) -> Callable:
    auth = HTTPBearer(auto_error=False, scheme_name=f"wifi_{role}")

    def authenticate(
        request: Request, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(auth)]
    ) -> WifiProvisioning:
        service = request.app.state.wifi
        if service is None:
            raise HTTPException(503, "配网未启用")
        settings = request.app.state.settings
        expected = settings.wifi_web_token if role == "web" else settings.wifi_device_token
        if credentials is None or not compare_digest(
            credentials.credentials.encode("utf-8"), expected.encode("ascii")
        ):
            raise HTTPException(401, "配网令牌无效", headers={"WWW-Authenticate": "Bearer"})
        return service

    return authenticate


WebAccess = Annotated[WifiProvisioning, Depends(require_role("web"))]
DeviceAccess = Annotated[WifiProvisioning, Depends(require_role("device"))]


class WebConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    ssid: str = Field(repr=False)
    password: SecretStr


class DeviceReport(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    id: int = Field(ge=1, le=MAX_ID)
    status: Literal["verifying", "connected", "failed"]
    reason: Literal["", "join_timeout", "service_timeout", "storage_error"] = ""


def read_json[Model: BaseModel](model: type[Model]) -> Callable:
    async def read(request: Request) -> Model:
        media_type = request.headers.get("content-type", "").split(";", 1)[0].lower()
        if media_type != "application/json":
            raise HTTPException(415, "请发送 JSON")
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > 4096:
                raise HTTPException(413, "请求体过大")
            body.extend(chunk)
        try:
            return model.model_validate_json(body)
        except ValidationError:
            # Validation errors include raw inputs by default.
            raise HTTPException(422, "配网请求格式无效") from None

    return read


@router.post("/config", status_code=202)
def submit_config(
    request: Request, wifi: WebAccess, value: Annotated[WebConfig, Depends(read_json(WebConfig))]
) -> dict:
    password = value.password.get_secret_value()
    if not valid_text(value.ssid, 1, 32) or not valid_text(password, 8, 63):
        raise HTTPException(422, "网络名称或密码的字节长度无效")
    if value.ssid == request.app.state.settings.wifi_hotspot_ssid:
        raise HTTPException(422, "家庭网络名称不能与引导热点相同")
    revision = wifi.submit(value.ssid, password)
    return {"id": revision, "status": "queued"}


@router.get("/config")
def get_config(wifi: DeviceAccess) -> Response:
    config = wifi.pull()
    if config is None:
        return Response(status_code=204)
    # JSONResponse sends a fixed Content-Length for the existing ESP32 reader.
    return JSONResponse({"id": config.id, "ssid": config.ssid, "password": config.password})


@router.get("/status")
def get_status(wifi: WebAccess) -> dict:
    return wifi.status()


@router.post("/status", status_code=204)
def put_status(
    wifi: DeviceAccess, value: Annotated[DeviceReport, Depends(read_json(DeviceReport))]
) -> Response:
    if (value.status == "failed") != bool(value.reason):
        raise HTTPException(422, "状态与失败原因不匹配")
    wifi.report(value.id, value.status, value.reason)
    return Response(status_code=204)
