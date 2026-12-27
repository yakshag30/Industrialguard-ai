from fastapi import APIRouter
from config import APP_NAME, APP_VERSION

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/system/info", tags=["system"])
def system_info():
    """System information endpoint."""
    available_modules = ["equipment", "sensor_reading", "prediction_history", "anomaly_event", "maintenance_recommendation"]
    return {
        "application": APP_NAME,
        "version": APP_VERSION,
        "available_modules": available_modules,
        "implementation_status": "Phase 1 – foundation and API",
    }
