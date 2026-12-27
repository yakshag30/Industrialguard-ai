"""Read-only monitoring endpoints for the IndustrialGuard AI dashboard."""

import json
import os

from fastapi import APIRouter, Query
from sqlalchemy import desc

from database import SessionLocal
from models import (
    AnomalyEvent,
    DatasetImport,
    Equipment,
    MaintenanceRecommendation,
    PredictionHistory,
    SensorReading,
)

router = APIRouter(prefix="/api", tags=["monitoring"])


def _iso(value):
    return value.isoformat() if value is not None else None


@router.get("/sensor-readings", tags=["monitoring"])
def list_sensor_readings(equipment_id: int | None = None, limit: int = Query(100, ge=1, le=500)):
    db = SessionLocal()
    try:
        q = db.query(SensorReading).order_by(desc(SensorReading.reading_id))
        if equipment_id is not None:
            q = q.filter(SensorReading.equipment_id == equipment_id)
        rows = q.limit(limit).all()
        items = [
            {
                "reading_id": r.reading_id,
                "equipment_id": r.equipment_id,
                "air_temperature": r.air_temperature,
                "process_temperature": r.process_temperature,
                "rotational_speed": r.rotational_speed,
                "torque": r.torque,
                "tool_wear": r.tool_wear,
                "recorded_at": _iso(r.recorded_at),
                "data_source": r.data_source,
            }
            for r in rows
        ]
        return {"readings": items, "count": len(items)}
    finally:
        db.close()


@router.get("/predictions/history", tags=["monitoring"])
def prediction_history(equipment_id: int | None = None, limit: int = Query(100, ge=1, le=500)):
    db = SessionLocal()
    try:
        q = db.query(PredictionHistory).order_by(desc(PredictionHistory.prediction_id))
        if equipment_id is not None:
            q = q.filter(PredictionHistory.equipment_id == equipment_id)
        rows = q.limit(limit).all()
        names = {e.equipment_id: e.equipment_name for e in db.query(Equipment).all()}
        items = [
            {
                "prediction_id": r.prediction_id,
                "equipment_id": r.equipment_id,
                "equipment_name": names.get(r.equipment_id, f"Equipment #{r.equipment_id}"),
                "failure_probability": r.failure_probability,
                "predicted_status": r.predicted_status,
                "predicted_failure_mode": r.predicted_failure_mode,
                "model_version": r.model_version,
                "created_at": _iso(r.created_at),
            }
            for r in rows
        ]
        return {"predictions": items, "count": len(items)}
    finally:
        db.close()


@router.get("/anomalies", tags=["monitoring"])
def list_anomalies(equipment_id: int | None = None, limit: int = Query(100, ge=1, le=500)):
    db = SessionLocal()
    try:
        q = db.query(AnomalyEvent).order_by(desc(AnomalyEvent.anomaly_id))
        if equipment_id is not None:
            q = q.filter(AnomalyEvent.equipment_id == equipment_id)
        rows = q.limit(limit).all()
        names = {e.equipment_id: e.equipment_name for e in db.query(Equipment).all()}
        items = [
            {
                "anomaly_id": r.anomaly_id,
                "equipment_id": r.equipment_id,
                "equipment_name": names.get(r.equipment_id, f"Equipment #{r.equipment_id}"),
                "anomaly_score": r.anomaly_score,
                "anomaly_status": r.anomaly_status,
                "affected_parameters": r.affected_parameters,
                "detected_at": _iso(r.detected_at),
                "acknowledgement_status": bool(r.acknowledgement_status),
            }
            for r in rows
        ]
        return {"anomalies": items, "count": len(items)}
    finally:
        db.close()


@router.get("/maintenance-recommendations", tags=["monitoring"])
def list_recommendations(equipment_id: int | None = None, limit: int = Query(100, ge=1, le=500)):
    db = SessionLocal()
    try:
        q = db.query(MaintenanceRecommendation).order_by(
            desc(MaintenanceRecommendation.recommendation_id)
        )
        if equipment_id is not None:
            q = q.filter(MaintenanceRecommendation.equipment_id == equipment_id)
        rows = q.limit(limit).all()
        names = {e.equipment_id: e.equipment_name for e in db.query(Equipment).all()}
        items = [
            {
                "recommendation_id": r.recommendation_id,
                "equipment_id": r.equipment_id,
                "equipment_name": names.get(r.equipment_id, f"Equipment #{r.equipment_id}"),
                "predicted_issue": r.predicted_issue,
                "risk_category": r.risk_category,
                "recommended_action": r.recommended_action,
                "recommendation_status": r.recommendation_status,
                "created_at": _iso(r.created_at),
            }
            for r in rows
        ]
        return {"recommendations": items, "count": len(items)}
    finally:
        db.close()


@router.get("/ml/overview", tags=["monitoring"])
def ml_overview():
    """Return the deployed model version report, its artifacts and dataset imports."""
    import os
    from datetime import datetime, timezone

    import ml_registry

    base = ml_registry.BACKEND_DIR
    paths = ml_registry.paths()
    report = ml_registry.load_report()
    # Report the anomaly threshold of the same deployed version folder.
    threshold = ml_registry.load_anomaly_threshold()
    if threshold is not None:
        anomaly = report.setdefault("anomaly_detection", {})
        anomaly["threshold"] = threshold

    models = []
    artifacts_root = paths["artifacts_root"]
    for root, _dirs, files in os.walk(artifacts_root):
        for name in sorted(files):
            if name.endswith(".joblib"):
                path = os.path.join(root, name)
                models.append(
                    {
                        "name": name.replace("_pipeline.joblib", ""),
                        "path": os.path.relpath(path, base).replace("\\", "/"),
                        "size_kb": round(os.path.getsize(path) / 1024, 1),
                        "modified": datetime.fromtimestamp(os.path.getmtime(path), tz=timezone.utc).isoformat(),
                    }
                )
    dataset_records = []
    db = SessionLocal()
    try:
        for r in db.query(DatasetImport).order_by(desc(DatasetImport.id)).limit(10).all():
            dataset_records.append(
                {
                    "id": r.id,
                    "original_filename": r.original_filename,
                    "source": r.source,
                    "records_count": r.records_count,
                    "uploaded_at": _iso(r.uploaded_at),
                }
            )
    finally:
        db.close()
    return {
        "report": report,
        "artifacts": models,
        "dataset_records": dataset_records,
        "deployed": {
            "model_version": paths["version"],
            "versioned": paths["deployed"],
            "overall_model": ml_registry.select_overall_model(report),
            "selection_rule": ml_registry.SELECTION_RULE,
        },
    }


@router.get("/dataset/records", tags=["monitoring"])
def dataset_records(limit: int = Query(50, ge=1, le=500)):
    """Return recent dataset import records."""
    db = SessionLocal()
    try:
        from models import DatasetImport
        rows = db.query(DatasetImport).order_by(desc(DatasetImport.id)).limit(limit).all()
        items = [
            {
                "id": r.id,
                "original_filename": r.original_filename,
                "source": r.source,
                "records_count": r.records_count,
                "uploaded_at": _iso(r.uploaded_at),
            }
            for r in rows
        ]
        return {"records": items, "count": len(items)}
    finally:
        db.close()
