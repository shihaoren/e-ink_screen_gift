import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .api import router
from .config import BACKEND_DIR, Settings
from .database import initialize
from .services.wifi import WifiProvisioning
from .wifi_api import router as wifi_router

WEB_DIR = BACKEND_DIR / "dist" / "wifi"


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        initialize(config.database)
        app.state.settings = config
        wifi = WifiProvisioning.from_settings(config)
        app.state.wifi = wifi
        cleanup = asyncio.create_task(wifi.clear_expired_configurations()) if wifi else None
        try:
            yield
        finally:
            if cleanup is not None:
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

    @app.get("/", include_in_schema=False)
    @app.get("/wifi", include_in_schema=False)
    async def wifi_page():
        index = WEB_DIR / "index.html"
        if not has_assets or not index.is_file():
            raise HTTPException(503, "请先在 my-love-project 运行 npm run build 并重启服务")
        return FileResponse(
            index,
            headers={
                "Cache-Control": "no-store",
                "Content-Security-Policy": (
                    "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; "
                    "base-uri 'none'; form-action 'none'"
                ),
            },
        )

    return app


app = create_app()
