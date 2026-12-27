"""Prediction API routes for IndustrialGuard AI.

Loads the deployed model version (see ml_registry.py) and provides endpoints for
overall failure prediction, per-failure-mode prediction, anomaly detection, and
a combined assessment.

Notes:
- The overall model is chosen by a documented rule (ml_registry.SELECTION_RULE),
  not hard-coded.
- Anomaly detection is separate from failure classification. An anomaly is a
  deviation from normal operating data, not a confirmed failure.
- No silent fallback returns "low risk" when the model fails: the API raises an
  error instead of inventing a result.
"""

import os
from datetime import datetime, timezone
from typing import Literal, Optional

import joblib
import pandas as pd
from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

import ml_registry
from database import SessionLocal
from models import AnomalyEvent, Equipment, MaintenanceRecommendation, PredictionHistory

router = APIRouter(prefix="/api/predictions", tags=["predictions"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ------------------------------------------------------------------ #
#  Model loading (once per process)                                  #
# ------------------------------------------------------------------ #
PATHS = ml_registry.paths()
MODEL_VERSION = PATHS["version"]
MODELS_DIR = PATHS["overall_dir"]
MODE_MODELS_DIR = PATHS["modes_dir"]
ANOMALY_DIR = PATHS["anomaly_dir"]

REPORT = ml_registry.load_report()
OVERALL_MODEL_NAME = ml_registry.select_overall_model(REPORT)
MODEL_VERSION_LABEL = f"{OVERALL_MODEL_NAME}@{MODEL_VERSION}"

FAILURE_MODES = ["TWF", "HDF", "PWF", "OSF", "RNF"]
OVERALL_MODEL_NAMES = ["LogisticRegression", "RandomForest", "GradientBoosting", "XGBoost"]


def _load_joblib(path):
    if not os.path.exists(path):
        return None
    return joblib.load(path)


pipelines = {}
load_error = None
for _name in OVERALL_MODEL_NAMES:
    _p = _load_joblib(os.path.join(MODELS_DIR, f"{_name}_pipeline.joblib"))
    if _p is not None:
        pipelines[_name] = _p
if not pipelines:
    load_error = f"No overall failure pipelines found in {MODELS_DIR}"
if OVERALL_MODEL_NAME not in pipelines and pipelines:
    # Configured/selected model is missing: keep a working model and report it.
    OVERALL_MODEL_NAME = next(iter(pipelines))
    MODEL_VERSION_LABEL = f"{OVERALL_MODEL_NAME}@{MODEL_VERSION}"

mode_pipelines = {}
mode_load_errors = {}


def _load_failure_mode_pipelines():
    loaded = {}
    errors = {}
    for mode in FAILURE_MODES:
        path = os.path.join(MODE_MODELS_DIR, mode, f"logistic_{mode}_pipeline.joblib")
        try:
            pipeline = _load_joblib(path)
        except Exception:
            errors[mode] = "load_failed"
            continue
        if pipeline is None:
            errors[mode] = "missing"
            continue
        loaded[mode] = pipeline
    return loaded, errors


def _mode_unavailable(mode: str, reason: str):
    return HTTPException(
        status_code=503,
        detail={
            "code": "failure_mode_prediction_unavailable",
            "mode": mode,
            "reason": reason,
            "message": f"Prediction for failure mode {mode} is unavailable.",
        },
    )


mode_pipelines, mode_load_errors = _load_failure_mode_pipelines()

iso_pipeline = _load_joblib(os.path.join(ANOMALY_DIR, "isolation_forest_pipeline.joblib"))
anomaly_threshold = ml_registry.load_anomaly_threshold()


# ------------------------------------------------------------------ #
#  Request / response schemas                                        #
# ------------------------------------------------------------------ #
class SensorInput(BaseModel):
    equipment_id: Optional[int] = Field(None, description="Existing equipment record id")
    product_type: Literal["L", "M", "H"] = Field(
        "L", description="Product variant / quality grade used by the AI4I dataset (L, M or H)"
    )
    air_temperature: float = Field(..., ge=-50, le=400, description="Air temperature (K)")
    process_temperature: float = Field(..., ge=-50, le=400, description="Process temperature (K)")
    rotational_speed: float = Field(..., ge=0, le=3000, description="Rotational speed RPM")
    torque: float = Field(..., ge=0, le=500, description="Torque Nm")
    tool_wear: float = Field(..., ge=0, le=500, description="Tool wear minutes")


class PredictionResponse(BaseModel):
    prediction_id: int
    equipment_id: Optional[int]
    model_name: str
    model_version: Optional[str] = None
    predicted_class: int  # 0 = no failure, 1 = failure
    predicted_failure_mode: Optional[str] = None
    failure_probability: Optional[float] = None
    risk_category: str  # "low", "medium" or "high" (uncalibrated probability bands)
    timestamp: str


class FailureModeResponse(BaseModel):
    mode: str
    predicted_class: int
    probability: Optional[float] = None
    confusion_matrix: list = []


class AnomalyResponse(BaseModel):
    anomaly_score: float
    anomaly_status: str  # "normal" or "anomaly"
    threshold: float


class CombinedResponse(BaseModel):
    failure: PredictionResponse
    failure_modes: dict[str, FailureModeResponse]
    anomaly: AnomalyResponse
    timestamp: str


# ------------------------------------------------------------------ #
#  Helpers                                                           #
# ------------------------------------------------------------------ #
FEATURE_COLUMNS = [
    "Type",
    "Air temperature",
    "Process temperature",
    "Rotational speed",
    "Torque",
    "Tool wear",
]
ANOMALY_COLUMNS = ["Air temperature", "Process temperature", "Rotational speed", "Torque", "Tool wear"]

MODE_ACTIONS = {
    "TWF": "Inspect and replace the cutting tool; schedule tool change before next shift.",
    "HDF": "Check heat dissipation and coolant flow; inspect cooling system.",
    "PWF": "Verify power supply and drive electronics; inspect motor current.",
    "OSF": "Reduce rotational speed or load; check for overstrain on the drive.",
    "RNF": "Inspect bearings and seals; investigate random failure causes.",
}


def _prepare_features(sensor: SensorInput) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Type": sensor.product_type,
                "Air temperature": sensor.air_temperature,
                "Process temperature": sensor.process_temperature,
                "Rotational speed": sensor.rotational_speed,
                "Torque": sensor.torque,
                "Tool wear": sensor.tool_wear,
            }
        ]
    )[FEATURE_COLUMNS]


def _prepare_anomaly_features(sensor: SensorInput) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Air temperature": sensor.air_temperature,
                "Process temperature": sensor.process_temperature,
                "Rotational speed": sensor.rotational_speed,
                "Torque": sensor.torque,
                "Tool wear": sensor.tool_wear,
            }
        ]
    )[ANOMALY_COLUMNS]


def _check_equipment(db: Session, equipment_id: Optional[int]):
    if equipment_id is not None and db.get(Equipment, equipment_id) is None:
        raise HTTPException(status_code=404, detail="equipment_id not found")


def _risk_from_probability(prob):
    if prob is None:
        return "low"
    if prob >= 0.7:
        return "high"
    if prob >= 0.4:
        return "medium"
    return "low"


def _run_overall(sensor: SensorInput):
    """Return (model_name, predicted_class, probability, risk, X)."""
    if not pipelines:
        raise HTTPException(status_code=503, detail="ML pipelines not loaded")
    pipe = pipelines.get(OVERALL_MODEL_NAME)
    if pipe is None:
        raise HTTPException(status_code=503, detail="Selected failure model is not available")
    X = _prepare_features(sensor)
    try:
        pred = int(pipe.predict(X)[0])
        prob = float(pipe.predict_proba(X)[:, 1][0]) if hasattr(pipe, "predict_proba") else None
    except Exception as exc:  # never invent a "no failure" result
        raise HTTPException(status_code=500, detail="Model prediction failed") from exc
    return OVERALL_MODEL_NAME, pred, prob, _risk_from_probability(prob), X


def _run_failure_modes(X: pd.DataFrame):
    results = {}
    for mode in FAILURE_MODES:
        pipe = mode_pipelines.get(mode)
        if pipe is None:
            raise _mode_unavailable(mode, mode_load_errors.get(mode, "unavailable"))
        try:
            pred = int(pipe.predict(X)[0])
            prob = float(pipe.predict_proba(X)[:, 1][0]) if hasattr(pipe, "predict_proba") else None
        except Exception as exc:
            raise _mode_unavailable(mode, "prediction_failed") from exc
        results[mode] = FailureModeResponse(
            mode=mode, predicted_class=pred, probability=prob, confusion_matrix=[]
        )
    return results


def _top_failure_mode(X: pd.DataFrame):
    """Return (mode, probability) for the most likely failure mode."""
    best_mode, best_prob = None, None
    for mode in FAILURE_MODES:
        pipe = mode_pipelines.get(mode)
        if pipe is None:
            raise _mode_unavailable(mode, mode_load_errors.get(mode, "unavailable"))
        try:
            prob = float(pipe.predict_proba(X)[:, 1][0])
        except Exception as exc:
            raise _mode_unavailable(mode, "prediction_failed") from exc
        if best_prob is None or prob > best_prob:
            best_mode, best_prob = mode, prob
    return best_mode, best_prob


def _run_anomaly(sensor: SensorInput):
    if iso_pipeline is None:
        raise HTTPException(status_code=503, detail="Anomaly model not available")
    if anomaly_threshold is None:
        raise HTTPException(status_code=503, detail="Anomaly threshold not available")
    try:
        score = float(iso_pipeline.score_samples(_prepare_anomaly_features(sensor))[0])
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Anomaly scoring failed") from exc
    status = "anomaly" if score < anomaly_threshold else "normal"
    return score, status, anomaly_threshold


# ------------------------------------------------------------------ #
#  Endpoints                                                         #
# ------------------------------------------------------------------ #
@router.post("/failure", response_model=PredictionResponse, tags=["overall"])
def predict_overall_failure(sensor: SensorInput = Body(...), db: Session = Depends(get_db)):
    """Predict overall machine failure with the deployed model and save the result."""
    _check_equipment(db, sensor.equipment_id)
    model_name, pred, prob, risk, X = _run_overall(sensor)

    pred_id = 0
    eq_id = sensor.equipment_id
    ts = datetime.now(timezone.utc).isoformat()
    top_mode, _ = _top_failure_mode(X) if pred == 1 else (None, None)

    if eq_id is not None:
        new_pred = PredictionHistory(
            equipment_id=eq_id,
            failure_probability=prob if prob is not None else 0.0,
            predicted_status="failure" if pred == 1 else "no failure",
            predicted_failure_mode=top_mode if pred == 1 else None,
            model_version=MODEL_VERSION_LABEL,
        )
        db.add(new_pred)
        db.commit()
        db.refresh(new_pred)
        pred_id = new_pred.prediction_id
        if new_pred.created_at:
            ts = new_pred.created_at.isoformat()

        if pred == 1 or (prob is not None and prob >= 0.4):
            issue = top_mode or "Elevated failure risk"
            action = MODE_ACTIONS.get(
                top_mode, "Inspect the machine and schedule preventive maintenance."
            )
            rec = MaintenanceRecommendation(
                equipment_id=eq_id,
                predicted_issue=issue,
                risk_category=risk,
                recommended_action=action,
                recommendation_status="pending",
            )
            db.add(rec)
            db.commit()

    return PredictionResponse(
        prediction_id=pred_id,
        equipment_id=eq_id,
        model_name=model_name,
        model_version=MODEL_VERSION_LABEL,
        predicted_class=pred,
        predicted_failure_mode=top_mode if pred == 1 else None,
        failure_probability=prob,
        risk_category=risk,
        timestamp=ts,
    )


@router.post("/failure-modes", response_model=dict[str, FailureModeResponse], tags=["modes"])
def predict_failure_modes(sensor: SensorInput = Body(...), db: Session = Depends(get_db)):
    """Predict each failure mode independently (modes are not mutually exclusive)."""
    _check_equipment(db, sensor.equipment_id)
    return _run_failure_modes(_prepare_features(sensor))


@router.post("/anomaly", response_model=AnomalyResponse, tags=["anomaly"])
def detect_anomaly(sensor: SensorInput = Body(...), db: Session = Depends(get_db)):
    """Run Isolation Forest anomaly detection on the sensor reading."""
    _check_equipment(db, sensor.equipment_id)
    score, status, threshold = _run_anomaly(sensor)
    if sensor.equipment_id is not None:
        db.add(
            AnomalyEvent(
                equipment_id=sensor.equipment_id,
                anomaly_score=score,
                anomaly_status=status,
                affected_parameters=None,
            )
        )
        db.commit()
    return AnomalyResponse(anomaly_score=score, anomaly_status=status, threshold=threshold)


@router.post("/combined", response_model=CombinedResponse, tags=["combined"])
def combined_assessment(sensor: SensorInput = Body(...), db: Session = Depends(get_db)):
    """Return failure, failure-mode and anomaly results in one payload."""
    _check_equipment(db, sensor.equipment_id)
    model_name, pred, prob, risk, X = _run_overall(sensor)
    top_mode, _ = _top_failure_mode(X) if pred == 1 else (None, None)
    mode_results = _run_failure_modes(X)
    score, status, threshold = _run_anomaly(sensor)
    ts = datetime.now(timezone.utc).isoformat()
    return CombinedResponse(
        failure=PredictionResponse(
            prediction_id=0,
            equipment_id=sensor.equipment_id,
            model_name=model_name,
            model_version=MODEL_VERSION_LABEL,
            predicted_class=pred,
            predicted_failure_mode=top_mode if pred == 1 else None,
            failure_probability=prob,
            risk_category=risk,
            timestamp=ts,
        ),
        failure_modes=mode_results,
        anomaly=AnomalyResponse(anomaly_score=score, anomaly_status=status, threshold=threshold),
        timestamp=ts,
    )
