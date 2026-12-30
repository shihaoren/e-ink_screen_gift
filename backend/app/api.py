import sqlite3

from fastapi import APIRouter, HTTPException, Request, Response

from .database import read_version
from .preview_api import preview
from .publish_api import PublishRoute
from .publish_api import router as publish_router

router = APIRouter(prefix="/api/v1")
router.include_router(publish_router)
router.add_api_route(
    "/preview",
    preview,
    methods=["POST"],
    response_class=Response,
    route_class_override=PublishRoute,
    responses={200: {"content": {"image/png": {}}}},
)


@router.get("/health")
def health(request: Request) -> dict[str, str | int]:
    try:
        version = read_version(request.app.state.settings.database)
    except sqlite3.Error as exc:
        raise HTTPException(503, "数据库不可用") from exc
    return {"status": "ok", "schema_version": version}
