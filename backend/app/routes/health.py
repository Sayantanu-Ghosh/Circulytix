"""
CircuLytix v2 — Health Check Route
"""
from fastapi import APIRouter
from app.core.config import settings
from app.core.database import get_database

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check():
    """Health check endpoint returning server and database status."""
    db = get_database()
    db_status = "connected" if db is not None else "disconnected"

    # Try to ping MongoDB
    if db is not None:
        try:
            await db.command("ping")
        except Exception:
            db_status = "error"

    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database": db_status,
    }
