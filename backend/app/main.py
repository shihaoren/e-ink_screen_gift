import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from .api import router
from .config import Settings
from .database import initialize
from .services.wifi import WifiProvisioning
from .wifi_api import router as wifi_router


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
    return app


app = create_app()
