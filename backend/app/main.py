from contextlib import asynccontextmanager

from fastapi import FastAPI

from .api import router
from .config import Settings
from .database import initialize


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        initialize(config.database)
        app.state.settings = config
        yield

    app = FastAPI(title="七色墨水屏", lifespan=lifespan)
    app.include_router(router)
    return app


app = create_app()
