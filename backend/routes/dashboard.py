from fastapi import APIRouter
from models import Equipment, SensorReading, PredictionHistory, AnomalyEvent, MaintenanceRecommendation
from database import SessionLocal

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard/summary", tags=["dashboard"])
def dashboard_summary():
    """Return counts derived from the database."""
    db = SessionLocal()
    total_equipment = db.query(Equipment).count()
    healthy = db.query(Equipment).filter(Equipment.operating_status == "healthy").count()
    warning = db.query(Equipment).filter(Equipment.operating_status == "warning").count()
    critical = db.query(Equipment).filter(Equipment.operating_status == "critical").count()
    # Anomaly events store status "anomaly"; legacy rows may store "active".
    # Count only events that are not acknowledged yet.
    active_anomalies = (
        db.query(AnomalyEvent)
        .filter(
            AnomalyEvent.anomaly_status.in_(["anomaly", "active"]),
            AnomalyEvent.acknowledgement_status == False,  # noqa: E712
        )
        .count()
    )
    recorded_predictions = db.query(PredictionHistory).count()
    db.close()

    return {
        "total_equipment": total_equipment,
        "healthy_equipment": healthy,
        "warning_equipment": warning,
        "critical_equipment": critical,
        "active_anomalies": active_anomalies,
        "recorded_predictions": recorded_predictions,
    }