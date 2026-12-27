from fastapi import APIRouter
from sqlalchemy import text

import config
from database import SessionLocal

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", tags=["health"])
def health():
    """Health check endpoint with a real database check."""
    db_status = "connected"
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "disconnected"
    finally:
        db.close()

    return {
        "status": "ok",
        "application": config.APP_NAME,
        "api_version": config.APP_VERSION,
        "database_status": db_status,
    }
