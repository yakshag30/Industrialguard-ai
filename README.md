# IndustrialGuard AI

IndustrialGuard AI is a predictive maintenance dashboard. It uses the AI4I 2020 predictive maintenance dataset to train machine learning models. It predicts machine failure, failure modes, and anomalies. A React dashboard shows the results.

The IoT sensor data in this project is **simulated**. It is not from physical machines.

## Project layout

```
backend/    FastAPI API, ML models, SQLite database, tests
frontend/   React + Vite dashboard (industrialguard-frontend)
data/raw/   AI4I 2020 dataset (ai4i2020.csv)
```

## Requirements

- Python 3.11 or newer
- Bun (or Node.js 20 or newer) for the frontend

## Backend setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
python main.py                   # starts the API on http://127.0.0.1:8000
```

The SQLite database is created automatically on first start.

Run the tests:

```bash
cd backend
python -m pytest -q
```

## Frontend setup

```bash
cd frontend/industrialguard-frontend
bun install
bun run dev                      # opens on http://127.0.0.1:5173
```

Production build:

```bash
bun run build
```

## Configuration

| Variable | File | Purpose |
|---|---|---|
| `DATABASE_URL` | `backend/.env` | Database connection (default: local SQLite) |
| `CORS_ORIGINS` | `backend/.env` | Frontend origins allowed to call the API |
| `VITE_BACKEND_URL` | `frontend/industrialguard-frontend/.env` | Backend URL used by the dashboard |

Never commit `.env` files. Only `.env.example` is tracked.

## Models and data

- The deployed model version is in `backend/models/versions/v2026.12.27/`. It has the trained pipelines, `metadata.json` and `phase3_final_report.json`.
- `backend/models/failure_prediction/`, `backend/models/failure_modes/` and `backend/models/anomaly_detection/` are old (legacy) files. The API uses them only when the version folder is missing.
- The deployed version is set by `MODEL_VERSION` in `backend/.env` (default: `v2026.12.27`).
- The overall failure model served by the API is selected by the rule: highest PR-AUC among models with recall >= 0.6 on the test split. For `v2026.12.27` this is XGBoost.
- The dataset is in `data/raw/ai4i2020.csv`.
- To train a full new version (leakage-safe, fixed seed 42): set `MODEL_VERSION` to a new value, then run `cd backend && python phase3_ml.py`. The script refuses to overwrite an existing version folder.
- `python train_anomaly_model.py` retrains only the anomaly model into the configured version folder and also refuses to overwrite.
- Prediction inputs include the product type (`Type`: `L`, `M` or `H`). The prediction form has a selector for it.
