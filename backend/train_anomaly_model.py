"""Train and save the Isolation Forest anomaly model for IndustrialGuard AI.

This is a legacy helper. For a full leakage-safe run use phase3_ml.py.
This helper now follows the same rules as phase3_ml.py:
- Reads data/raw/ai4i2020.csv (relative to the backend folder).
- Fits on TRAIN-split normal rows only (Machine failure == 0), seed 42.
- Sets the threshold on the TRAIN-split normal scores (5th percentile).
- Does NOT overwrite the old model files in models/anomaly_detection/.
  It writes into models/versions/<MODEL_VERSION>/anomaly_detection/ (default
  v2026.12.27) and refuses to overwrite a non-empty folder.

Run from the backend folder: python train_anomaly_model.py
"""

import json
import os

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.model_selection import train_test_split

import config

RENAME_MAP = {
    "Air temperature [K]": "Air temperature",
    "Process temperature [K]": "Process temperature",
    "Rotational speed [rpm]": "Rotational speed",
    "Torque [Nm]": "Torque",
    "Tool wear [min]": "Tool wear",
}
COLUMNS = ["Air temperature", "Process temperature", "Rotational speed", "Torque", "Tool wear"]
SEED = 42


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base, "models", "versions", config.MODEL_VERSION, "anomaly_detection")
    if os.path.isdir(out_dir) and os.listdir(out_dir):
        raise SystemExit(
            f"{out_dir} already exists and is not empty. "
            "Set MODEL_VERSION to a new version to train again."
        )
    os.makedirs(out_dir, exist_ok=True)

    csv_path = os.path.join(base, "..", "data", "raw", "ai4i2020.csv")
    df = pd.read_csv(csv_path).rename(columns=RENAME_MAP)
    features = df[COLUMNS].astype(float)
    target = df["Machine failure"].astype(int)

    # Same split as phase3_ml.py: fit on train-split normal rows only.
    X_train, X_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=SEED, stratify=target
    )
    train_normal = X_train[y_train == 0]
    if len(train_normal) < 20:
        raise SystemExit("Not enough normal readings to train the anomaly model.")

    model = IsolationForest(contamination="auto", random_state=SEED)
    model.fit(train_normal)
    threshold = float(np.percentile(model.score_samples(train_normal), 5))

    joblib.dump(model, os.path.join(out_dir, "isolation_forest_pipeline.joblib"))
    with open(os.path.join(out_dir, "threshold.json"), "w", encoding="utf-8") as f:
        json.dump(
            {
                "threshold": round(threshold, 6),
                "trained_on": int(len(train_normal)),
                "threshold_rule": "5th percentile of train-normal score_samples",
                "model_version": config.MODEL_VERSION,
            },
            f,
            indent=2,
        )
    print(f"Trained Isolation Forest on {len(train_normal)} train-normal rows. Threshold: {threshold:.6f}")


if __name__ == "__main__":
    main()
