"""Phase 3 – Machine Learning Engine for IndustrialGuard AI

Fresh run of the AI4I 2020 pipeline on the real dataset in data/raw/ai4i2020.csv.

Fixes applied in this revision:
1. Dataset path is relative to the project root (no hard-coded Git Bash path).
2. Raw CSV column names with units (e.g. "Air temperature [K]") are renamed to the
   feature names used by the serving API.
3. negative_samples used bitwise NOT on an integer column (~y_mode). Fixed to (y_mode == 0).sum().
4. Anomaly detection is fitted on TRAIN normal rows only (no test leakage) and the
   threshold and the test scores both use score_samples (same scale).
5. Models and reports are written to a versioned folder under backend/models/versions/<VERSION>.
   The existing models in backend/models/ and the old phase3_*.json files are NOT overwritten.
6. Cross-validation uses the training split only. The 20% test split is evaluated once,
   after training, with fixed seed 42.
"""

import hashlib
import json
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    GradientBoostingClassifier,
    IsolationForest,
    RandomForestClassifier,
)
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 42
TEST_SIZE = 0.2
VERSION = os.environ.get("IG_MODEL_VERSION", "v2026.12.27")

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data" / "raw" / "ai4i2020.csv"
OUT_ROOT = ROOT / "backend" / "models" / "versions" / VERSION

FEATURE_COLS = [
    "Type",
    "Air temperature",
    "Process temperature",
    "Rotational speed",
    "Torque",
    "Tool wear",
]
CATEGORICAL_COLS = ["Type"]
NUMERIC_COLS = [c for c in FEATURE_COLS if c not in CATEGORICAL_COLS]
FAILURE_MODES = ["TWF", "HDF", "PWF", "OSF", "RNF"]
TARGET_COLS = ["Machine failure", *FAILURE_MODES]

# Raw CSV columns -> feature names used by the API / pipelines
RENAME_MAP = {
    "Air temperature [K]": "Air temperature",
    "Process temperature [K]": "Process temperature",
    "Rotational speed [rpm]": "Rotational speed",
    "Torque [Nm]": "Torque",
    "Tool wear [min]": "Tool wear",
}


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_preprocess() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_COLS),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_COLS),
        ]
    )


def main():
    # -------------------------------------------------
    # 1. Guard: do not overwrite an existing versioned folder
    # -------------------------------------------------
    if OUT_ROOT.exists() and any(OUT_ROOT.iterdir()):
        raise SystemExit(
            f"Version folder already exists: {OUT_ROOT}\n"
            "Set IG_MODEL_VERSION to a new version name to keep old artifacts."
        )

    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    REPORT_DIR = OUT_ROOT / "reports"
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    # -------------------------------------------------
    # 2. Load dataset
    # -------------------------------------------------
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Dataset not found at {CSV_PATH}")

    dataset_checksum = sha256_of(CSV_PATH)
    df = pd.read_csv(CSV_PATH)
    df = df.rename(columns=RENAME_MAP)

    expected_cols = [*FEATURE_COLS, *TARGET_COLS]
    missing_cols = [c for c in expected_cols if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Dataset is missing expected columns: {missing_cols}")

    # -------------------------------------------------
    # 3. Audit
    # -------------------------------------------------
    audit = {
        "dataset_source": "https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset",
        "dataset_status": "synthetic",
        "dataset_path": str(CSV_PATH.relative_to(ROOT)),
        "dataset_sha256": dataset_checksum,
        "total_records": int(len(df)),
        "columns": list(df.columns),
        "missing_per_column": {c: int(v) for c, v in df.isnull().sum().items()},
        "duplicate_rows": int(df.duplicated().sum()),
        "negative_or_invalid": {
            "non_positive_rotational_speed": int((df["Rotational speed"] <= 0).sum()),
            "negative_torque": int((df["Torque"] < 0).sum()),
            "negative_tool_wear": int((df["Tool wear"] < 0).sum()),
            "bad_type_values": int((~df["Type"].isin(["L", "M", "H"])).sum()),
        },
        "dtypes": {c: str(t) for c, t in df.dtypes.items()},
        "machine_failure_distribution": {
            str(k): int(v) for k, v in df["Machine failure"].value_counts().sort_index().items()
        },
        "failure_modes": {
            col: {str(k): int(v) for k, v in df[col].value_counts().sort_index().items()}
            for col in FAILURE_MODES
        },
    }
    pos = int((df["Machine failure"] == 1).sum())
    neg = int((df["Machine failure"] == 0).sum())
    audit["machine_failure_imbalance"] = {
        "positive": pos,
        "negative": neg,
        "positive_rate": round(pos / len(df), 4),
    }

    # Leakage check: input features must not contain any target column
    overlap = set(FEATURE_COLS) & set(TARGET_COLS)
    if overlap:
        raise ValueError(f"Target leakage: target columns in features: {overlap}")

    with open(REPORT_DIR / "phase3_audit.json", "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)
    print("Audit saved to", REPORT_DIR / "phase3_audit.json")

    # -------------------------------------------------
    # 4. Train/test split (stratified, fixed seed)
    # -------------------------------------------------
    from sklearn.model_selection import train_test_split

    X_df = df[FEATURE_COLS]
    y_df = df["Machine failure"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X_df, y_df, test_size=TEST_SIZE, random_state=SEED, stratify=y_df
    )

    # Duplicate check across split (row overlap on input features)
    train_keys = set(map(tuple, X_train.astype(str).to_numpy()))
    test_keys = set(map(tuple, X_test.astype(str).to_numpy()))
    split_overlap = len(train_keys & test_keys)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)

    # -------------------------------------------------
    # 5. Helper to train & evaluate
    # -------------------------------------------------
    def train_evaluate(model, name: str, out_dir: Path):
        pipe = Pipeline(steps=[("preprocess", build_preprocess()), ("clf", model)])

        # Model selection / CV: training split only
        cv_scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="roc_auc")

        # Final fit on training split, single evaluation on untouched test split
        pipe.fit(X_train, y_train)
        y_pred = pipe.predict(X_test)
        y_proba = pipe.predict_proba(X_test)[:, 1]

        tn, fp, fn, tp = confusion_matrix(y_test, y_pred, labels=[0, 1]).ravel()
        metrics = {
            "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
            "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, y_proba)), 4),
            "pr_auc": round(float(average_precision_score(y_test, y_proba)), 4),
            "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
            "confusion_matrix_labels": "[[TN, FP], [FN, TP]]",
            "true_positives": int(tp),
            "true_negatives": int(tn),
            "false_positives": int(fp),
            "false_negatives": int(fn),
            "test_support": {
                "class_0": int((y_test == 0).sum()),
                "class_1": int((y_test == 1).sum()),
            },
            "cv_roc_auc_mean": round(float(np.mean(cv_scores)), 4),
            "cv_roc_auc_std": round(float(np.std(cv_scores)), 4),
            "cv_folds": 5,
            "cv_scoring": "roc_auc",
            "cv_data": "training split only",
        }

        # Permutation importance on the test split (interpretation only)
        try:
            perm = permutation_importance(pipe, X_test, y_test, n_repeats=5, random_state=SEED)
            metrics["permutation_importance"] = {
                FEATURE_COLS[i]: round(float(perm.importances_mean[i]), 4)
                for i in range(len(FEATURE_COLS))
            }
        except Exception as e:
            metrics["permutation_importance_err"] = str(e)

        out_dir.mkdir(parents=True, exist_ok=True)
        joblib.dump(pipe, out_dir / f"{name}_pipeline.joblib")
        return pipe, metrics

    # -------------------------------------------------
    # 6. Train overall machine-failure models
    # -------------------------------------------------
    pred_dir = OUT_ROOT / "failure_prediction"
    models_config = {
        "LogisticRegression": LogisticRegression(
            max_iter=1000, class_weight="balanced", solver="lbfgs"
        ),
        "RandomForest": RandomForestClassifier(
            n_estimators=200, random_state=SEED, class_weight="balanced"
        ),
        "GradientBoosting": GradientBoostingClassifier(random_state=SEED),
    }

    results = {}
    for name, mdl in models_config.items():
        print(f"Training {name} ...")
        _, metrics = train_evaluate(mdl, name, pred_dir)
        results[name] = metrics
        print(f"{name} done: acc={metrics['accuracy']} recall={metrics['recall']} pr_auc={metrics['pr_auc']}")

    # XGBoost if installed and compatible
    try:
        from xgboost import XGBClassifier

        xgb_mdl = XGBClassifier(
            eval_metric="logloss",
            n_estimators=200,
            random_state=SEED,
            n_jobs=-1,
            tree_method="hist",
            subsample=0.8,
            colsample_bytree=0.8,
        )
        print("Training XGBoost ...")
        _, metrics = train_evaluate(xgb_mdl, "XGBoost", pred_dir)
        results["XGBoost"] = metrics
        print(f"XGBoost done: acc={metrics['accuracy']} recall={metrics['recall']} pr_auc={metrics['pr_auc']}")
    except Exception as e:
        results["XGBoost"] = {"error": str(e)}
        print("XGBoost could not be trained:", e)

    # -------------------------------------------------
    # 7. Failure-mode binary classification (same train/test split)
    # -------------------------------------------------
    mode_results = {}
    for mode in FAILURE_MODES:
        print(f"\n--- Failure mode: {mode} ---")
        y_mode = df[mode].astype(int)
        y_tr = y_mode.loc[X_train.index]
        y_te = y_mode.loc[X_test.index]

        pipe = Pipeline(
            steps=[
                ("preprocess", build_preprocess()),
                ("clf", LogisticRegression(max_iter=1000, class_weight="balanced")),
            ]
        )
        pipe.fit(X_train, y_tr)
        y_pred = pipe.predict(X_test)
        y_proba = pipe.predict_proba(X_test)[:, 1]

        tn, fp, fn, tp = confusion_matrix(y_te, y_pred, labels=[0, 1]).ravel()
        res = {
            "accuracy": round(float(accuracy_score(y_te, y_pred)), 4),
            "precision": round(float(precision_score(y_te, y_pred, zero_division=0)), 4),
            "recall": round(float(recall_score(y_te, y_pred, zero_division=0)), 4),
            "f1": round(float(f1_score(y_te, y_pred, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y_te, y_proba)), 4),
            "pr_auc": round(float(average_precision_score(y_te, y_proba)), 4),
            "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
            "confusion_matrix_labels": "[[TN, FP], [FN, TP]]",
            "true_positives": int(tp),
            "true_negatives": int(tn),
            "false_positives": int(fp),
            "false_negatives": int(fn),
            "train_positive_samples": int(y_tr.sum()),
            "train_negative_samples": int((y_tr == 0).sum()),
            "test_positive_samples": int(y_te.sum()),
            "test_negative_samples": int((y_te == 0).sum()),
            "positive_samples": int(y_mode.sum()),
            "negative_samples": int((y_mode == 0).sum()),
            "note": "Failure modes are not mutually exclusive. Each mode is a separate binary model.",
        }
        mode_results[mode] = res

        mode_dir = OUT_ROOT / "failure_modes" / mode
        mode_dir.mkdir(parents=True, exist_ok=True)
        joblib.dump(pipe, mode_dir / f"logistic_{mode}_pipeline.joblib")
        print(
            f"{mode}: precision={res['precision']} recall={res['recall']} "
            f"f1={res['f1']} pr_auc={res['pr_auc']} test_pos={res['test_positive_samples']}"
        )

    with open(REPORT_DIR / "phase3_failure_modes.json", "w", encoding="utf-8") as f:
        json.dump(mode_results, f, indent=2)

    # -------------------------------------------------
    # 8. Anomaly detection (Isolation Forest)
    #    Fit on TRAIN normal rows only. Threshold and test score use score_samples.
    # -------------------------------------------------
    print("\n--- Isolation Forest anomaly detection ---")
    train_normal = X_train.loc[y_train == 0, NUMERIC_COLS].astype(float)
    X_test_num = X_test[NUMERIC_COLS].astype(float)

    if_model = IsolationForest(contamination="auto", random_state=SEED)
    if_model.fit(train_normal)

    train_scores = if_model.score_samples(train_normal)
    threshold = float(np.percentile(train_scores, 5))
    test_scores = if_model.score_samples(X_test_num)
    anomaly_labels = (test_scores < threshold).astype(int)

    # Reference evaluation only: anomalies are NOT confirmed failures.
    anomaly_labels_arr = np.asarray(anomaly_labels)
    y_test_vals = y_test.to_numpy()
    tn, fp, fn, tp = confusion_matrix(y_test_vals, anomaly_labels_arr, labels=[0, 1]).ravel()
    anomaly_info = {
        "model": "IsolationForest",
        "contamination": "auto",
        "fit_data": "training split, Machine failure == 0 only",
        "fit_rows": int(len(train_normal)),
        "threshold_rule": "5th percentile of score_samples on training normal rows",
        "threshold": round(threshold, 6),
        "score_function": "score_samples (same scale for threshold and test)",
        "test_rows": int(len(X_test_num)),
        "test_anomaly_count": int(anomaly_labels_arr.sum()),
        "test_false_positive_rate": round(float(fp / (fp + tn)) if (fp + tn) else 0.0, 4),
        "test_flagged_negative": int(fp),
        "test_flagged_positive": int(tp),
        "precision_vs_failure_label": round(float(tp / (tp + fp)) if (tp + fp) else 0.0, 4),
        "recall_vs_failure_label": round(float(tp / (tp + fn)) if (tp + fn) else 0.0, 4),
        "f1_vs_failure_label": round(
            float(2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) else 0.0, 4
        ),
        "confusion_matrix_vs_failure": [[int(tn), int(fp)], [int(fn), int(tp)]],
        "confusion_matrix_labels": "[[TN, FP], [FN, TP]]",
        "note": (
            "Anomaly detection is evaluated against the Machine Failure label for reference only. "
            "An anomaly is a deviation from normal operating data, not a confirmed failure."
        ),
    }
    anomaly_dir = OUT_ROOT / "anomaly_detection"
    anomaly_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(if_model, anomaly_dir / "isolation_forest_pipeline.joblib")
    with open(anomaly_dir / "threshold.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "threshold": round(threshold, 6),
                "score_function": "score_samples",
                "trained_on": int(len(train_normal)),
                "version": VERSION,
            },
            f,
            indent=2,
        )
    with open(REPORT_DIR / "phase3_anomaly.json", "w", encoding="utf-8") as f:
        json.dump(anomaly_info, f, indent=2)
    print("Anomaly info saved to", REPORT_DIR / "phase3_anomaly.json")

    # -------------------------------------------------
    # 9. Model metadata (version, checksum, seed, feature order)
    # -------------------------------------------------
    metadata = {
        "model_version": VERSION,
        "created_at": pd.Timestamp.utcnow().isoformat(),
        "random_seed": SEED,
        "dataset_path": str(CSV_PATH.relative_to(ROOT)),
        "dataset_sha256": dataset_checksum,
        "dataset_status": "synthetic",
        "split": {
            "method": "train_test_split",
            "test_size": TEST_SIZE,
            "stratified_on": "Machine failure",
            "random_state": SEED,
            "train_records": int(len(X_train)),
            "test_records": int(len(X_test)),
            "train_test_feature_overlap": int(split_overlap),
            "cv_folds": 5,
            "cv_data": "training split only",
        },
        "features": {
            "names_in_order": FEATURE_COLS,
            "categorical": CATEGORICAL_COLS,
            "numeric": NUMERIC_COLS,
            "excluded_targets": TARGET_COLS,
        },
        "preprocessing": {
            "numeric": "StandardScaler",
            "categorical": "OneHotEncoder(handle_unknown='ignore')",
            "fit_on": "training split only (inside pipeline / CV folds)",
        },
        "pipelines": {
            "overall_failure": list(results.keys()),
            "failure_modes": FAILURE_MODES,
            "anomaly_detection": ["isolation_forest_pipeline.joblib"],
        },
    }
    with open(OUT_ROOT / "metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    # -------------------------------------------------
    # 10. Final report JSON for this version
    # -------------------------------------------------
    final_report = {
        "model_version": VERSION,
        "dataset_sha256": dataset_checksum,
        "audit": audit,
        "model_comparison": results,
        "failure_mode_classification": mode_results,
        "anomaly_detection": anomaly_info,
        "seed": SEED,
        "train_test_split": {
            "test_size": TEST_SIZE,
            "random_state": SEED,
            "stratified_on": "Machine failure",
            "train_records": int(len(X_train)),
            "test_records": int(len(X_test)),
            "train_test_feature_overlap": int(split_overlap),
        },
        "features_used": FEATURE_COLS,
        "excluded_targets": TARGET_COLS,
        "preprocessing": {
            "numeric": NUMERIC_COLS,
            "categorical": CATEGORICAL_COLS,
            "scaler": "StandardScaler",
            "encoder": "OneHotEncoder",
            "fit_on": "training split only",
        },
        "cv": {"n_splits": 5, "shuffle": True, "random_state": SEED, "data": "training split only"},
    }
    with open(REPORT_DIR / "phase3_final_report.json", "w", encoding="utf-8") as f:
        json.dump(final_report, f, indent=2)
    # Also copy the final report to the version root for convenience
    with open(OUT_ROOT / "phase3_final_report.json", "w", encoding="utf-8") as f:
        json.dump(final_report, f, indent=2)
    print("Final report saved to", OUT_ROOT / "phase3_final_report.json")

    # -------------------------------------------------
    # 11. Print concise summary
    # -------------------------------------------------
    print("\n=== PHASE 3 SUMMARY ===")
    print(f"Version: {VERSION}")
    print(f"Records: {audit['total_records']}")
    print(f"Positive machine-failure rate: {audit['machine_failure_imbalance']['positive_rate'] * 100:.2f}%")
    for m, r in mode_results.items():
        print(
            f"Mode {m}: precision={r['precision']}, recall={r['recall']}, "
            f"f1={r['f1']}, pr_auc={r['pr_auc']}, test_pos={r['test_positive_samples']}"
        )
    print("Model comparison:")
    for name, m in results.items():
        if "error" in m:
            print(f"  {name}: ERROR {m['error']}")
        else:
            print(
                f"  {name}: accuracy={m['accuracy']}, recall={m['recall']}, "
                f"f1={m['f1']}, pr_auc={m['pr_auc']}, roc_auc={m['roc_auc']}"
            )
    print(
        "Isolation Forest vs failure label precision/recall/fpr:",
        anomaly_info["precision_vs_failure_label"],
        anomaly_info["recall_vs_failure_label"],
        anomaly_info["test_false_positive_rate"],
    )


if __name__ == "__main__":
    main()
