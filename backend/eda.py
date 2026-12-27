"""
Reusable Exploratory Data Analysis (EDA) module for IndustrialGuard AI.

Provides functions to compute:
- Univariate distributions (value counts / stats) for any column.
- Pairwise Pearson correlation matrix for numeric columns.
- Target analysis: how each numeric feature relates to the binary Machine failure label.

All functions accept a pandas DataFrame and return plain Python objects
(dict, numpy array, etc.) so the results can be serialized to JSON
for the frontend or stored in audit files.
"""

from __future__ import annotations

import os

import pandas as pd
import numpy as np


def compute_distribution(df: pd.DataFrame, column: str) -> dict:
    """
    Return simple distribution statistics for a single column.

    Includes:
    - total count (non‑null)
    - unique count
    - most frequent value (mode) and its count
    - missing count
    - value counts (as dict) – limited to the top 20 categories to keep payload small.

    Parameters
    ----------
    df : pd.DataFrame
        The dataset to examine.
    column : str
        Column name must exist in ``df``.

    Returns
    -------
    dict
        {
            "total": int,
            "missing": int,
            "unique": int,
            "mode": {
                "value": <object>,
                "count": int
            },
            "top_values": { <value>: <count>, ... }   # at most 20 entries
        }
    """
    if column not in df.columns:
        raise ValueError(f"Column '{column}' not found in DataFrame.")

    series = df[column]
    total = int(series.notna().sum())
    missing = int(series.isna().sum())
    unique = int(series.nunique())
    mode_val = series.mode().iloc[0] if not series.mode().empty else None
    mode_count = int(series.value_counts().iloc[0]) if total > 0 else 0

    # top 20 values by count
    vc = series.value_counts(dropna=False)
    top_dict = {str(v): int(c) for v, c in vc.head(20).items()}

    return {
        "total": total,
        "missing": missing,
        "unique": unique,
        "mode": {"value": mode_val, "count": mode_count},
        "top_values": top_dict,
    }


def compute_correlation_matrix(df: pd.DataFrame, numeric_cols: list[str] | None = None) -> dict:
    """
    Compute a Pearson correlation matrix for all numeric columns.

    If ``numeric_cols`` is None the function auto‑selects columns with
    numeric dtype (int or float). Non‑numeric columns are ignored.

    Returns
    -------
    dict
        {
            "columns": [str, ...],               # ordered list used for the matrix
            "matrix": [ [float, ...], ... ]       # 2‑D list (list of lists)
        }
    """
    if numeric_cols is None:
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    # Keep only columns that actually exist in the frame
    numeric_cols = [c for c in numeric_cols if c in df.columns]
    if len(numeric_cols) < 2:
        return {"columns": [], "matrix": []}

    # Compute Pearson correlation; pandas automatically skips NaN pairwise
    corr_df = df[numeric_cols].corr(method="pearson")
    cols = corr_df.columns.tolist()
    matrix = corr_df.values.tolist()

    return {"columns": cols, "matrix": matrix}


def compute_target_analysis(
    df: pd.DataFrame,
    feature_cols: list[str],
    target_col: str = "Machine failure",
) -> dict:
    """
    Analyse how each numeric feature relates to the binary target.

    For every feature in ``feature_cols`` the function returns:
    - overall positive rate (target==1) in the whole dataset
    - positive rate stratified by the feature's value (if categorical) or by quantile bins (if numeric)
    - point‑biserial correlation (numeric feature vs binary target)

    The output is structured as a dict keyed by feature name; each entry
    contains simple summary statistics that can be sent over JSON.

    Parameters
    ----------
    df : pd.DataFrame
        Full dataset that already contains the target column.
    feature_cols : list[str]
        Names of columns to analyse (should be a subset of df columns).
    target_col : str, default "Machine failure"
        Name of the binary target column.

    Returns
    -------
    dict
        {
            "<feature_name>": {
                "positive_rate": float,          # overall % of failures
                "positive_rate_by_feature": { <value or bin>: float, ... },
                "point_biserial_correlation": float | None,
            },
            ...
        }
    """
    if target_col not in df.columns:
        raise ValueError(f"Target column '{target_col}' not found in DataFrame.")

    # Ensure target is binary 0/1
    y = df[target_col].astype(int)

    result: dict = {}

    for feat in feature_cols:
        if feat not in df.columns:
            raise ValueError(f"Feature '{feat}' not found in DataFrame.")

        x = df[feat]

        # overall positive rate
        pos_rate = float((y == 1).mean())

        # Try to compute point‑biserial correlation if both are numeric
        pb_corr: float | None = None
        if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y):
            # scipy.stats.pointbiserialr would be ideal, but we avoid extra imports;
            # compute manually using covariance / std product
            x_vals = x.dropna().astype(float).values
            y_vals = y.dropna().astype(int).values
            # keep only rows where both are present
            mask = ~(np.isnan(x_vals) | np.isnan(y_vals))
            if mask.sum() > 2:  # need at least 3 points for a correlation
                x_clean = x_vals[mask]
                y_clean = y_vals[mask]
                mean_x = float(np.mean(x_clean))
                mean_y = float(np.mean(y_clean))
                cov = float(np.mean((x_clean - mean_x) * (y_clean - mean_y)))
                std_x = float(np.std(x_clean, ddof=0))
                std_y = float(np.std(y_clean, ddof=0))
                if std_x > 0 and std_y > 0:
                    pb_corr = cov / (std_x * std_y)
            pb_corr = round(pb_corr, 4) if pb_corr is not None else None

        # Stratified positive rate
        # If the feature is categorical (object or low‑cardinality), show per‑category rate
        if x.dtype == object or x.nunique() <= 20:
            # per‑category rate
            grp = df.groupby(x, dropna=False)[target_col].mean()
            pos_by = {str(k): round(float(v), 4) for k, v in grp.items()}
        else:
            # numeric: bin into 5 quantile bins and show rate per bin
            try:
                bins = pd.qcut(x, q=5, labels=False, duplicates="drop")
                grp = df.assign(_bin=bins).groupby("_bin", dropna=False)[target_col].mean()
                pos_by = {str(k): round(float(v), 4) for k, v in grp.items()}
            except Exception:
                pos_by = {}

        result[feat] = {
            "positive_rate": round(pos_rate, 4),
            "positive_rate_by_feature": pos_by,
            "point_biserial_correlation": pb_corr,
        }

    return result


# ------------------------------------------------------------------
# Example CLI usage (optional) – compute all three analyses for the
# AI4I 2020 dataset that lives in ``data/raw/`` and write JSON reports.
# ------------------------------------------------------------------
RENAME_MAP = {
    "Air temperature [K]": "Air temperature",
    "Process temperature [K]": "Process temperature",
    "Rotational speed [rpm]": "Rotational speed",
    "Torque [Nm]": "Torque",
    "Tool wear [min]": "Tool wear",
}


def load_ai4i(csv_path: str | None = None) -> pd.DataFrame:
    """Load the AI4I 2020 CSV and rename the bracket column names."""
    if csv_path is None:
        csv_path = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "ai4i2020.csv")
    df = pd.read_csv(csv_path)
    return df.rename(columns=RENAME_MAP)


if __name__ == "__main__":
    import json
    import os
    import sys

    csv_path = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "ai4i2020.csv")
    if not os.path.exists(csv_path):
        print(f"Dataset not found: {csv_path}", file=sys.stderr)
        sys.exit(1)

    df = load_ai4i(csv_path)

    feature_cols = ["Type", "Air temperature", "Process temperature",
                    "Rotational speed", "Torque", "Tool wear"]

    # 1 Distribution of columns
    dist_results = {}
    for c in df.columns:
        dist_results[c] = compute_distribution(df, c)

    # 2 Correlation matrix (numeric only)
    corr_results = compute_correlation_matrix(df)

    # 3 Target analysis
    target_results = compute_target_analysis(df, feature_cols)

    out_dir = os.path.join(os.path.dirname(__file__), "reports", "eda")
    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(out_dir, "distribution.json"), "w", encoding="utf-8") as f:
        json.dump(dist_results, f, indent=2, default=str)

    with open(os.path.join(out_dir, "correlation_matrix.json"), "w", encoding="utf-8") as f:
        json.dump(corr_results, f, indent=2, default=str)

    with open(os.path.join(out_dir, "target_analysis.json"), "w", encoding="utf-8") as f:
        json.dump(target_results, f, indent=2, default=str)

    print("EDA reports written to", out_dir)