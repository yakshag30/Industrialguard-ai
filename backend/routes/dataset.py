"""Dataset upload and inspection endpoints for IndustrialGuard AI."""

import hashlib
import json
import os

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

import ingestion
from database import SessionLocal
from ingestion import REQUIRED_COLUMNS
from models import DatasetImport

router = APIRouter(prefix="/api/dataset", tags=["dataset"])

MODE_COLUMNS = ["TWF", "HDF", "PWF", "OSF", "RNF"]


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _record(db: Session, rec_id: int) -> DatasetImport:
    rec = db.get(DatasetImport, rec_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Dataset record not found")
    return rec


def _raw_path(rec: DatasetImport) -> str:
    return os.path.join(ingestion.DATA_ROOT, f"ai4i2020_{rec.checksum[:8]}.csv")


@router.post("/upload", tags=["dataset"])
def upload_dataset(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload a CSV dataset (AI4I 2020 predictive maintenance schema)."""
    original_filename = os.path.basename(file.filename or "")
    if not original_filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")
    try:
        metadata = ingestion.save_raw_csv(file, original_filename)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read CSV file: {exc}") from exc

    if metadata["missing_columns"]:
        raise HTTPException(
            status_code=400,
            detail={"message": "CSV is missing required columns", "missing_columns": metadata["missing_columns"]},
        )

    rec = DatasetImport(
        original_filename=metadata["original_filename"],
        checksum=metadata["checksum"],
        source=metadata["source"],
        uploaded_at=metadata["uploaded_at"],
        records_count=metadata["records_count"],
        columns=metadata["columns"],
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"status": "uploaded", "metadata": metadata, "db_id": rec.id}


@router.get("/status/{rec_id}", tags=["dataset"])
def dataset_status(rec_id: int, db: Session = Depends(get_db)):
    """Return status of a dataset import by its DB id."""
    rec = _record(db, rec_id)
    return {
        "id": rec.id,
        "original_filename": rec.original_filename,
        "source": rec.source,
        "uploaded_at": rec.uploaded_at,
        "records_count": rec.records_count,
        "columns": json.loads(rec.columns),
    }


@router.get("/summary/{rec_id}", tags=["dataset"])
def dataset_summary(rec_id: int, db: Session = Depends(get_db)):
    """Return basic summary (rows, columns, missing values count)."""
    rec = _record(db, rec_id)
    filename = _raw_path(rec)
    if not os.path.exists(filename):
        raise HTTPException(status_code=404, detail="Raw dataset file not found")
    df = pd.read_csv(filename)
    return {
        "records": rec.records_count,
        "columns": json.loads(rec.columns),
        "missing_values": int(df.isnull().sum().sum()),
        "shape": list(df.shape),
    }


@router.get("/validation/{rec_id}", tags=["dataset"])
def dataset_validation(rec_id: int, db: Session = Depends(get_db)):
    """Return validation findings: missing columns, duplicate rows, infinite values."""
    rec = _record(db, rec_id)
    filename = _raw_path(rec)
    if not os.path.exists(filename):
        raise HTTPException(status_code=404, detail="Raw dataset file not found")
    df = pd.read_csv(filename)
    missing_cols = ingestion.validate_columns(df)
    infinite_values = {}
    numeric = df.select_dtypes(include="number")
    for col in numeric.columns:
        if not numeric[col].map(lambda v: v in (float("inf"), float("-inf"))).any():
            continue
        infinite_values[col] = "contains infinite values"
    return {
        "missing_required_columns": missing_cols,
        "duplicate_records": int(df.duplicated().sum()),
        "infinite_values": infinite_values,
    }


@router.get("/failure-distribution/{rec_id}", tags=["dataset"])
def failure_distribution(rec_id: int, db: Session = Depends(get_db)):
    """Return counts for overall machine failure and each failure mode."""
    rec = _record(db, rec_id)
    filename = _raw_path(rec)
    if not os.path.exists(filename):
        raise HTTPException(status_code=404, detail="Raw dataset file not found")
    df = pd.read_csv(filename)
    total_failure = int((df["Machine failure"] == 1).sum()) if "Machine failure" in df.columns else 0
    modes = {col: int((df[col] == 1).sum()) for col in MODE_COLUMNS if col in df.columns}
    return {"total_machine_failure": total_failure, "failure_modes": modes}
