import asyncio
import os
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .api import router
from .config import BACKEND_DIR, Settings
from .database import initialize
from .services.calendar import CalendarService
from .services.publishing import Publishing
from .services.wifi import WifiProvisioning
from .wifi_api import router as wifi_router

WEB_DIR = BACKEND_DIR / "dist" / "wifi"
# 只映射原站使用的三张本机图片，不挂载 public，也不把私人素材复制到 dist。
LOCAL_PUBLIC = BACKEND_DIR.parent / "my-love-project" / "public"
LOCAL_MEDIA = {
    "left": "avatar/jimmy.jpg",
    "right": "avatar/fang.jpg",
    "memory": "photo/Holding Hands.JPG",
}
LOOPBACK = {"localhost", "127.0.0.1", "::1"}

# 仅为 Vue 已知页面提供 history 路由，缺失的 API 和资源仍返回 404。
WEB_ROUTES = (
    "/",
    "/about",
    "/little",
    "/list",
    "/leaving",
    "/inkscreen",
    "/inkscreen/edit",
    "/inkscreen/preview",
    "/inkscreen/wifi",
    "/wifi",
)


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        initialize(config.database)
        app.state.settings = config
        app.state.calendar = CalendarService(config)
        publishing = Publishing.from_settings(config)
        app.state.publishing = publishing
        wifi = WifiProvisioning.from_settings(config)
        app.state.wifi = wifi

        async def expire_previews(service: Publishing):
            while True:
                await asyncio.sleep(30)
                service.cache.expire()

        cleanups = []
        if wifi:
            cleanups.append(asyncio.create_task(wifi.clear_expired_configurations()))
        if publishing:
            cleanups.append(asyncio.create_task(expire_previews(publishing)))
        try:
            yield
        finally:
            for cleanup in cleanups:
                cleanup.cancel()
                with suppress(asyncio.CancelledError):
                    await cleanup

    app = FastAPI(title="七色墨水屏", lifespan=lifespan)
    app.include_router(router)
    app.include_router(wifi_router)
    assets = WEB_DIR / "assets"
    has_assets = assets.is_dir()
    if has_assets:
        app.mount("/assets", StaticFiles(directory=assets))

    @app.get("/local-media/{slot}", include_in_schema=False)
    async def local_image(slot: str, request: Request):
        if slot not in LOCAL_MEDIA:
            raise HTTPException(404)
        headers = {"Cache-Control": "no-store", "Cross-Origin-Resource-Policy": "same-origin"}
        path = LOCAL_PUBLIC / LOCAL_MEDIA[slot]
        if (
            os.getenv("INK_LOCAL_MEDIA") != "1"
            or request.client is None
            or request.client.host not in LOOPBACK
            or request.url.hostname not in LOOPBACK
            or not path.is_file()
        ):
            return Response(status_code=204, headers=headers)
        return FileResponse(path, headers=headers)

    async def site_page():
        index = WEB_DIR / "index.html"
        if not has_assets or not index.is_file():
            raise HTTPException(503, "请先在 my-love-project 运行 npm run build 并重启服务")
        return FileResponse(
            index,
            headers={
                "Cache-Control": "no-store",
                "Content-Security-Policy": (
                    "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; "
                    "style-src 'self' https://fonts.googleapis.com; "
                    "font-src 'self' data: https://fonts.gstatic.com; "
                    "base-uri 'none'; form-action 'none'"
                ),
            },
        )

    for path in WEB_ROUTES:
        app.add_api_route(path, site_page, methods=["GET"], include_in_schema=False)

    return app


app = create_app()
