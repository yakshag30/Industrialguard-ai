from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text

import config
from database import SessionLocal

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", tags=["health"])
def health():
    """Health check endpoint with a real database check."""
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "application": config.APP_NAME,
                "api_version": config.APP_VERSION,
                "database_status": "disconnected",
                "error": {
                    "code": "database_unavailable",
                    "message": "The database connectivity check failed.",
                },
            },
        )

    return {
        "status": "ok",
        "application": config.APP_NAME,
        "api_version": config.APP_VERSION,
        "database_status": "connected",
    }
