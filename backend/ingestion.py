import hashlib
import os
import json
from datetime import datetime, timezone
from fastapi import UploadFile, File, HTTPException
import pandas as pd

DATA_ROOT = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(DATA_ROOT, exist_ok=True)

REQUIRED_COLUMNS = [
    "UDI", "Product ID", "Type",
    "Air temperature [K]", "Process temperature [K]",
    "Rotational speed [rpm]", "Torque [Nm]", "Tool wear [min]",
    "Machine failure", "TWF", "HDF", "PWF", "OSF", "RNF"
]

INTERNAL_NAMES = {
    "UDI": "equipment_record_id",
    "Product ID": "product_id",
    "Type": "product_type",
    "Air temperature [K]": "air_temperature_k",
    "Process temperature [K]": "process_temperature_k",
    "Rotational speed [rpm]": "rotational_speed_rpm",
    "Torque [Nm]": "torque_nm",
    "Tool wear [min]": "tool_wear_min",
    "Machine failure": "machine_failure",
    "TWF": "tool_wear_failure",
    "HDF": "heat_dissipation_failure",
    "PWF": "power_failure",
    "OSF": "overstrain_failure",
    "RNF": "random_failure"
}


def compute_checksum(filepath: str) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_columns(df: pd.DataFrame) -> list:
    """Return list of missing required columns."""
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    return missing


def save_raw_csv(uploaded_file: UploadFile, original_filename: str) -> dict:
    """Save uploaded CSV to data/raw, compute checksum, return metadata."""
    safe_name = os.path.basename(original_filename or "upload.csv")
    if not safe_name.lower().endswith(".csv"):
        safe_name += ".csv"
    tmp_path = os.path.join(DATA_ROOT, f".upload_{os.getpid()}_{safe_name}")
    with open(tmp_path, "wb") as buffer:
        buffer.write(uploaded_file.file.read())

    checksum = compute_checksum(tmp_path)

    # read a preview to count rows and columns
    df = pd.read_csv(tmp_path)
    records_count = len(df)
    columns_list = list(df.columns)

    # validate
    missing = validate_columns(df)
    if missing:
        # still save but mark missing
        pass

    # prepare metadata
    metadata = {
        "original_filename": original_filename,
        "checksum": checksum,
        "source": "upload",
        "uploaded_at": datetime.now(timezone.utc),
        "records_count": records_count,
        "columns": json.dumps(columns_list),
        "missing_columns": missing,
    }

    # also save a processed version? we just store raw
    # copy to a stable name based on checksum to avoid duplicates
    stable_path = os.path.join(DATA_ROOT, f"ai4i2020_{checksum[:8]}.csv")
    if not os.path.exists(stable_path):
        import shutil
        shutil.copy2(tmp_path, stable_path)

    # remove temp file
    if os.path.exists(tmp_path):
        os.remove(tmp_path)

    return metadata


def load_dataset(filename: str = "ai4i2020.csv") -> pd.DataFrame:
    """Load the official dataset if present, otherwise raise."""
    path = os.path.join(DATA_ROOT, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Dataset file {path} not found")
    return pd.read_csv(path)


__all__ = ["save_raw_csv", "load_dataset", "validate_columns", "REQUIRED_COLUMNS", "INTERNAL_NAMES"]
