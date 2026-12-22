import sqlite3

from fastapi import APIRouter, HTTPException, Request

from .database import read_version

router = APIRouter(prefix="/api/v1")


@router.get("/health")
def health(request: Request) -> dict[str, str | int]:
    try:
        version = read_version(request.app.state.settings.database)
    except sqlite3.Error as exc:
        raise HTTPException(503, "数据库不可用") from exc
    return {"status": "ok", "schema_version": version}
