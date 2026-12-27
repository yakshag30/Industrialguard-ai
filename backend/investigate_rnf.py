"""Train-split-only investigation of the RNF failure-mode model.

The untouched test split is never read. All model selection, threshold tuning
and feature checks use only the 8,000 training rows created by the same split
call as phase3_ml.py (seed 42, stratified on Machine failure).

Writes backend/reports/rnf_investigation.json. Does not change any deployed
artifact.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import RepeatedStratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from phase3_ml import CATEGORICAL_COLS, CSV_PATH, FEATURE_COLS, NUMERIC_COLS, RENAME_MAP, SEED, TEST_SIZE

ROOT = Path(__file__).resolve().parent
OUT_PATH = ROOT / "reports" / "rnf_investigation.json"
MODES = ["TWF", "HDF", "PWF", "OSF", "RNF"]
N_REPEATS = 5
N_SPLITS = 5


def preprocess():
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_COLS),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_COLS),
        ]
    )


def pipe(clf):
    return Pipeline([("preprocess", preprocess()), ("clf", clf)])


def oof_matrix(model_factory, X, y):
    """Out-of-fold probabilities per repeat. Returns shape (n_repeats, n_rows)."""
    cv = RepeatedStratifiedKFold(n_splits=N_SPLITS, n_repeats=N_REPEATS, random_state=SEED)
    probs = np.full((N_REPEATS, len(y)), np.nan)
    for i, (tr, va) in enumerate(cv.split(X, y)):
        rep = i // N_SPLITS
        m = model_factory()
        m.fit(X.iloc[tr], y.iloc[tr])
        probs[rep, va] = m.predict_proba(X.iloc[va])[:, 1]
    return probs


def summarize(probs, y):
    roc, pr, f1_at_half, prec_half, rec_half = [], [], [], [], []
    for rep in range(probs.shape[0]):
        p = probs[rep]
        roc.append(roc_auc_score(y, p))
        pr.append(average_precision_score(y, p))
        pred = (p >= 0.5).astype(int)
        f1_at_half.append(f1_score(y, pred, zero_division=0))
        prec_half.append(precision_score(y, pred, zero_division=0))
        rec_half.append(recall_score(y, pred, zero_division=0))
    return {
        "roc_auc_mean": round(float(np.mean(roc)), 4),
        "roc_auc_std": round(float(np.std(roc)), 4),
        "pr_auc_mean": round(float(np.mean(pr)), 4),
        "pr_auc_std": round(float(np.std(pr)), 4),
        "precision_at_0.5_mean": round(float(np.mean(prec_half)), 4),
        "recall_at_0.5_mean": round(float(np.mean(rec_half)), 4),
        "f1_at_0.5_mean": round(float(np.mean(f1_at_half)), 4),
    }


def best_threshold(probs, y):
    """Pick one threshold per repeat on OOF probabilities. Return mean metrics."""
    rows = []
    y_arr = y.to_numpy()
    for rep in range(probs.shape[0]):
        p = probs[rep]
        order = np.argsort(-p, kind="mergesort")
        ps = p[order]
        ys = y_arr[order]
        tp = np.cumsum(ys)
        fp = np.cumsum(1 - ys)
        # Evaluate only at the last index of each group of equal scores.
        last = np.r_[ps[1:] != ps[:-1], True]
        tp, fp, ps = tp[last], fp[last], ps[last]
        fn = int(y_arr.sum()) - tp
        denom = 2 * tp + fp + fn
        f1 = np.divide(2 * tp, denom, out=np.zeros(len(tp), dtype=float), where=denom > 0)
        # Tie-break on precision so a threshold that flags fewer rows wins.
        prec = np.divide(tp, tp + fp, out=np.zeros(len(tp), dtype=float), where=(tp + fp) > 0)
        score = f1 + 1e-6 * prec
        idx = int(np.argmax(score))
        t = float(ps[idx])
        pred = (p >= t).astype(int)
        rows.append(
            {
                "threshold": round(t, 6),
                "f1": round(float(f1_score(y, pred, zero_division=0)), 4),
                "precision": round(float(precision_score(y, pred, zero_division=0)), 4),
                "recall": round(float(recall_score(y, pred, zero_division=0)), 4),
                "flagged": int(pred.sum()),
                "tp": int(((pred == 1) & (y == 1)).sum()),
                "fp": int(((pred == 1) & (y == 0)).sum()),
            }
        )
    n_pos = int(y.sum())
    n_neg = int((y == 0).sum())
    return {
        "mean_f1": round(float(np.mean([r["f1"] for r in rows])), 4),
        "mean_precision": round(float(np.mean([r["precision"] for r in rows])), 4),
        "mean_recall": round(float(np.mean([r["recall"] for r in rows])), 4),
        "mean_tp": round(float(np.mean([r["tp"] for r in rows])), 2),
        "mean_fp": round(float(np.mean([r["fp"] for r in rows])), 2),
        "mean_flagged_per_1000_normal": round(
            float(np.mean([r["fp"] for r in rows])) / n_neg * 1000, 2
        ),
        "mean_threshold": round(float(np.mean([r["threshold"] for r in rows])), 6),
        "positives_per_repeat": n_pos,
    }


def main():
    df = pd.read_csv(CSV_PATH).rename(columns=RENAME_MAP)
    X_all = df[FEATURE_COLS]
    y_all = df["Machine failure"].astype(int)

    # Same split call as phase3_ml.py. Keep only the training indices.
    X_train, X_test, y_train, y_test = train_test_split(
        X_all, y_all, test_size=TEST_SIZE, random_state=SEED, stratify=y_all
    )
    del X_test, y_test  # the test split is not used in this investigation

    y = df.loc[X_train.index, "RNF"].astype(int)
    n_pos = int(y.sum())
    n_neg = int((y == 0).sum())
    pos_rows = df.loc[X_train.index][y == 1]

    other_modes = [m for m in MODES if m != "RNF"]
    co_occurring = (pos_rows[other_modes].sum(axis=1) > 0).astype(int)

    report = {
        "scope": "training split only; untouched test split not used",
        "seed": SEED,
        "train_rows": int(len(y)),
        "rnf_positive_rows": n_pos,
        "rnf_negative_rows": n_neg,
        "rnf_positive_rate": round(n_pos / len(y), 5),
        "positives_by_product_type": {str(k): int(v) for k, v in pos_rows["Type"].value_counts().items()},
        "positives_with_another_failure_mode": int(co_occurring.sum()),
        "positives_also_flagged_modes": {m: int(pos_rows[m].sum()) for m in other_modes},
        "univariate_feature_check": {},
    }

    # Univariate signal on train only
    for col in NUMERIC_COLS:
        a = X_train.loc[y == 1, col].astype(float)
        b = X_train.loc[y == 0, col].astype(float)
        auc_raw = roc_auc_score(y, X_train[col].astype(float))
        _, pval = mannwhitneyu(a, b, alternative="two-sided")
        report["univariate_feature_check"][col] = {
            "auc_raw": round(float(auc_raw), 4),
            "auc_abs_signal": round(float(max(auc_raw, 1 - auc_raw)), 4),
            "mann_whitney_p": round(float(pval), 4),
            "positive_mean": round(float(a.mean()), 3),
            "negative_mean": round(float(b.mean()), 3),
        }
    # Categorical check
    rate_by_type = {}
    for t in ["L", "M", "H"]:
        mask = X_train["Type"] == t
        rate_by_type[t] = {
            "rows": int(mask.sum()),
            "rnf_positives": int(y[mask].sum()),
            "rate": round(float(y[mask].mean()), 5),
        }
    report["univariate_feature_check"]["Type"] = rate_by_type

    # Permutation check: how large is the best univariate |AUC - 0.5| by chance?
    Xnum = X_train[NUMERIC_COLS].astype(float).to_numpy()
    rng = np.random.default_rng(SEED)
    yv = y.to_numpy()

    def max_abs_signal(labels):
        best = 0.0
        for j in range(Xnum.shape[1]):
            a = roc_auc_score(labels, Xnum[:, j])
            best = max(best, abs(a - 0.5))
        return best

    observed = max_abs_signal(yv)
    n_perm = 500
    ge = 0
    for _ in range(n_perm):
        if max_abs_signal(rng.permutation(yv)) >= observed:
            ge += 1
    report["permutation_check"] = {
        "observed_best_univariate_abs_auc_signal": round(float(observed), 4),
        "permutations": n_perm,
        "p_value": round(float((ge + 1) / (n_perm + 1)), 4),
    }

    models = {
        "dummy_prior": lambda: pipe(DummyClassifier(strategy="prior")),
        "logistic_unweighted": lambda: pipe(LogisticRegression(max_iter=1000)),
        "logistic_balanced": lambda: pipe(LogisticRegression(max_iter=1000, class_weight="balanced")),
        "logistic_balanced_C0.01": lambda: pipe(
            LogisticRegression(max_iter=1000, class_weight="balanced", C=0.01)
        ),
        "logistic_balanced_C0.1": lambda: pipe(
            LogisticRegression(max_iter=1000, class_weight="balanced", C=0.1)
        ),
        "logistic_balanced_C10": lambda: pipe(
            LogisticRegression(max_iter=1000, class_weight="balanced", C=10)
        ),
        "random_forest_balanced": lambda: pipe(
            RandomForestClassifier(
                n_estimators=200,
                random_state=SEED,
                class_weight="balanced_subsample",
                min_samples_leaf=1,
            )
        ),
        "xgboost_unweighted": None,
        "xgboost_weighted": None,
        "xgboost_weighted_depth2": None,
    }
    try:
        from xgboost import XGBClassifier

        models["xgboost_unweighted"] = lambda: pipe(
            XGBClassifier(
                n_estimators=200,
                max_depth=3,
                learning_rate=0.05,
                subsample=0.9,
                colsample_bytree=0.9,
                eval_metric="logloss",
                random_state=SEED,
                n_jobs=1,
            )
        )
        models["xgboost_weighted"] = lambda: pipe(
            XGBClassifier(
                n_estimators=200,
                max_depth=3,
                learning_rate=0.05,
                subsample=0.9,
                colsample_bytree=0.9,
                scale_pos_weight=n_neg / max(n_pos, 1),
                eval_metric="logloss",
                random_state=SEED,
                n_jobs=1,
            )
        )
        models["xgboost_weighted_depth2"] = lambda: pipe(
            XGBClassifier(
                n_estimators=200,
                max_depth=2,
                learning_rate=0.05,
                subsample=0.9,
                colsample_bytree=0.9,
                scale_pos_weight=n_neg / max(n_pos, 1),
                eval_metric="logloss",
                random_state=SEED,
                n_jobs=1,
            )
        )
    except Exception as exc:  # pragma: no cover
        report["xgboost_note"] = f"xgboost unavailable: {exc}"

    report["cv_setup"] = {
        "type": "RepeatedStratifiedKFold",
        "n_splits": N_SPLITS,
        "n_repeats": N_REPEATS,
        "random_state": SEED,
        "note": "All folds come from the training split only.",
    }
    report["models"] = {}
    store_probs = {}
    for name, factory in models.items():
        if factory is None:
            continue
        probs = oof_matrix(factory, X_train, y)
        res = summarize(probs, y)
        if name in ("logistic_balanced", "xgboost_weighted", "random_forest_balanced", "logistic_unweighted"):
            res["threshold_tuned_on_oof"] = best_threshold(probs, y)
            store_probs[name] = probs
        report["models"][name] = res
        print(name, res, flush=True)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("Saved", OUT_PATH)


if __name__ == "__main__":
    main()
