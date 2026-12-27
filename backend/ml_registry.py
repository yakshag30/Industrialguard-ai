"""Resolve the deployed model version and its paths for IndustrialGuard AI.

The deployed version is chosen by config.MODEL_VERSION (env MODEL_VERSION).
If the matching folder under backend/models/versions/<version>/ exists, the API
loads its pipelines and report. Otherwise the API falls back to the legacy
pipelines in backend/models/ so the application keeps working.
"""

import json
import os

import config

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_ROOT = os.path.join(BACKEND_DIR, "models")
VERSION = config.MODEL_VERSION
VERSION_DIR = os.path.join(MODELS_ROOT, "versions", VERSION)

# Documented criterion used to pick the overall failure model for serving.
SELECTION_RULE = (
    "highest PR-AUC (average precision) among models with recall >= 0.6 "
    "on the untouched test split; tie-break on ROC-AUC"
)
MIN_RECALL = 0.6


def has_version():
    """Return True when the configured version folder has a final report."""
    return os.path.isdir(VERSION_DIR) and os.path.exists(
        os.path.join(VERSION_DIR, "phase3_final_report.json")
    )


def paths():
    """Return the active model/report directories."""
    if has_version():
        d = VERSION_DIR
        return {
            "version": VERSION,
            "deployed": True,
            "report": os.path.join(d, "phase3_final_report.json"),
            "metadata": os.path.join(d, "metadata.json"),
            "overall_dir": os.path.join(d, "failure_prediction"),
            "modes_dir": os.path.join(d, "failure_modes"),
            "anomaly_dir": os.path.join(d, "anomaly_detection"),
            "artifacts_root": d,
        }
    return {
        "version": "legacy",
        "deployed": False,
        "report": os.path.join(BACKEND_DIR, "phase3_final_report.json"),
        "metadata": None,
        "overall_dir": os.path.join(MODELS_ROOT, "failure_prediction"),
        "modes_dir": os.path.join(MODELS_ROOT, "failure_modes"),
        "anomaly_dir": os.path.join(MODELS_ROOT, "anomaly_detection"),
        "artifacts_root": MODELS_ROOT,
    }


def load_report():
    """Load the active final report JSON. Return {} when missing or invalid."""
    report_path = paths()["report"]
    try:
        with open(report_path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def select_overall_model(report=None):
    """Pick the overall failure model by the documented selection rule."""
    if report is None:
        report = load_report()
    models = report.get("model_comparison") or {}
    best_name, best_key = None, None
    for name, m in models.items():
        if not isinstance(m, dict) or "error" in m:
            continue
        recall = m.get("recall")
        pr_auc = m.get("pr_auc")
        if recall is None or pr_auc is None or recall < MIN_RECALL:
            continue
        key = (float(pr_auc), float(m.get("roc_auc") or 0.0))
        if best_key is None or key > best_key:
            best_key, best_name = key, name
    return best_name or "RandomForest"


def load_anomaly_threshold():
    """Return the deployed anomaly threshold, or None when no threshold file exists."""
    path = os.path.join(paths()["anomaly_dir"], "threshold.json")
    try:
        with open(path, encoding="utf-8") as f:
            value = json.load(f).get("threshold")
        return float(value) if value is not None else None
    except Exception:
        return None
