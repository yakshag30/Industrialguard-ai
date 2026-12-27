# IndustrialGuard AI

IndustrialGuard AI is a local predictive-maintenance dashboard and API built around the **AI4I 2020 synthetic benchmark dataset**. It demonstrates machine-failure classification, failure-mode classification, and anomaly scoring on benchmark-style input. It does not connect to physical machines, receive live IoT telemetry, or provide safety-certified predictions. Treat all results as demonstrations, not operational maintenance or safety advice.

## Architecture

- **Frontend:** React 19, Vite 8, React Router, Framer Motion, and Three.js/React Three Fiber for the visual digital-twin page. The frontend calls the API using `VITE_BACKEND_URL`.
- **Backend:** Python FastAPI and Uvicorn, with SQLAlchemy and SQLite by default. The API serves predictions, database-backed dashboard data, dataset inspection, and model metadata.
- **Persistence:** SQLAlchemy creates the tables at backend startup. The configured database stores equipment, dataset-import metadata, sensor readings, prediction history, anomaly events, and maintenance recommendations.
- **Models and data:** Versioned scikit-learn/joblib pipelines and an XGBoost pipeline are under `backend/models/versions/`; the source CSV is under `data/raw/`.

The 3D machine is a frontend visualization, not a digital twin connected to a machine. The live-sensor page polls the readings endpoint, but this repository has no sensor simulator, telemetry connector, or application route that inserts sensor readings.

## Features

- Overview and database-backed equipment/dashboard summaries.
- Interactive 3D machine visualization.
- Failure predictions, independent predictions for five failure modes, and anomaly scoring.
- Prediction history, anomaly-event, and maintenance-recommendation views.
- Model/dataset reports and dataset validation endpoints.
- A live-sensor page that refreshes stored readings every five seconds; it remains empty unless readings are populated outside the application.

The routed Dataset & ML Models page displays the model report, artifacts, and import history. A separate `DatasetManagement.jsx` component has a stub upload control and is not connected to the app's routes, so there is no usable browser upload flow. The backend upload API exists independently.

## Dataset and models

The UCI [AI4I 2020 Predictive Maintenance Dataset](https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset) is **synthetic**, not collected from physical industrial equipment. It contains the product type, temperatures, rotational speed, torque, tool wear, an overall machine-failure label, and five failure-mode labels (`TWF`, `HDF`, `PWF`, `OSF`, and `RNF`). The training and inference inputs use product type (`L`, `M`, or `H`) and the five numeric sensor-like features.

`data/raw/ai4i2020.csv` is the canonical training input. `data/raw/ai4i2020_dc6630cd.csv` is a byte-for-byte duplicate of that file; the training scripts use the canonical filename.

The checked-in model version is `v2026.12.27`. It includes Logistic Regression, Random Forest, Gradient Boosting, and XGBoost overall-failure pipelines; one logistic-regression pipeline for each of the five failure modes; and an Isolation Forest anomaly pipeline. Inference selects the overall model using the rule in `backend/ml_registry.py`: highest PR-AUC among reported models with recall at least 0.6, with ROC-AUC as the tie-breaker. The currently checked-in report selects XGBoost. Risk labels are simple probability bands, not calibrated operational risk estimates; anomaly detection identifies deviations and does not establish that a failure has occurred.

Set `MODEL_VERSION` to choose the version folder used by the API. A configured version folder without its report falls back to legacy artifacts under `backend/models/`. If a failure-mode artifact is absent, the API currently returns class `0` with no probability for that mode; do not treat that fallback as a verified negative prediction.

To train a complete new model version, run from `backend` and set **`IG_MODEL_VERSION`** to a new, unused folder name (the existing version is protected from overwrite):

```bash
# macOS/Linux
IG_MODEL_VERSION=vNEXT python phase3_ml.py

# Windows PowerShell
$env:IG_MODEL_VERSION = "vNEXT"
python phase3_ml.py
```

The separate `train_anomaly_model.py` helper uses `MODEL_VERSION` from `backend/.env` and also refuses to overwrite existing artifacts.

## Requirements

- Python 3.11 or newer.
- Bun (the repository includes `bun.lock`) or a Node.js version supported by Vite 8.
- Git, if cloning the repository.

## Local setup

### Backend

From the repository root:

```powershell
cd backend
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS/Linux instead: source .venv/bin/activate
python -m pip install -r requirements.txt
```

The upload endpoint uses FastAPI's multipart form support, but **`python-multipart` is not listed in `backend/requirements.txt`**. Install it explicitly in a fresh environment before starting the API:

```bash
python -m pip install python-multipart
```

From the `backend` directory, copy `.env.example` to `.env` if you need to change backend settings:

```bash
cp .env.example .env
```

On Windows PowerShell, use `Copy-Item .env.example .env`. Start the API from the `backend` directory:

```bash
python main.py
```

This development entry point listens on `127.0.0.1:8000`. The API's interactive documentation is at `http://127.0.0.1:8000/docs`.

### Frontend

In another terminal, from the repository root:

```bash
cd frontend/industrialguard-frontend
bun install
```

Copy `.env.example` to `.env` in that frontend directory if the API is not at the default URL. Then run:

```bash
bun run dev
```

Vite serves the development app at `http://127.0.0.1:5173`. To make a production frontend bundle, run `bun run build`; use `bun run lint` for the frontend linter. `VITE_BACKEND_URL` is embedded at frontend build time, so set it before building for deployment.

### Environment variables

| Variable | Location | Meaning |
|---|---|---|
| `APP_NAME` | `backend/.env` | API application name; defaults to `IndustrialGuard AI`. |
| `APP_VERSION` | `backend/.env` | API version string; defaults to `0.1.0`. |
| `DATABASE_URL` | `backend/.env` | SQLAlchemy database URL; defaults to local SQLite at `./industrialguard.db` relative to the backend working directory. |
| `CORS_ORIGINS` | `backend/.env` | Comma-separated allowed browser origins. The default includes local Vite development and preview origins. |
| `MODEL_VERSION` | `backend/.env` | Model version folder loaded by the API and the standalone anomaly-training helper; defaults to `v2026.12.27`. |
| `BACKEND_URL` | `backend/.env` | Declared in configuration, but not used by the current backend routes. Set the frontend URL with `VITE_BACKEND_URL` instead. |
| `VITE_BACKEND_URL` | `frontend/industrialguard-frontend/.env` | Backend base URL used by frontend requests; defaults to `http://127.0.0.1:8000`. |
| `IG_MODEL_VERSION` | Training process environment | Output version name used by `phase3_ml.py`; use a new name to avoid overwriting existing model artifacts. |

Keep `.env` files and database files out of version control.

## API

All routes are under `/api`; use `/docs` for the generated OpenAPI interface.

| Method and path | Purpose |
|---|---|
| `GET /api/health` | API and database health details. |
| `GET /api/system/info` | Application and module information. |
| `GET /api/equipment` | List stored equipment. |
| `GET /api/dashboard/summary` | Database-derived equipment, anomaly, and prediction counts. |
| `POST /api/predictions/failure` | Overall failure prediction; records history/recommendations when an existing `equipment_id` is supplied. |
| `POST /api/predictions/failure-modes` | Independent predictions for `TWF`, `HDF`, `PWF`, `OSF`, and `RNF`. |
| `POST /api/predictions/anomaly` | Isolation Forest anomaly score; records an event when an existing `equipment_id` is supplied. |
| `POST /api/predictions/combined` | Overall, mode, and anomaly results in one response. |
| `GET /api/predictions/history` | Stored prediction history; accepts optional `equipment_id` and `limit`. |
| `GET /api/sensor-readings` | Stored readings; accepts optional `equipment_id` and `limit`. No current application endpoint creates these readings. |
| `GET /api/anomalies` | Stored anomaly events; accepts optional `equipment_id` and `limit`. |
| `GET /api/maintenance-recommendations` | Stored recommendations; accepts optional `equipment_id` and `limit`. |
| `GET /api/ml/overview` | Active model report, discovered artifacts, and imported-dataset metadata. |
| `GET /api/dataset/records` | Dataset-import records. |
| `POST /api/dataset/upload` | Multipart CSV upload with the AI4I schema; requires `python-multipart`. |
| `GET /api/dataset/status/{record_id}` | Imported dataset metadata. |
| `GET /api/dataset/summary/{record_id}` | Imported dataset dimensions and missing-value count. |
| `GET /api/dataset/validation/{record_id}` | Required-column, duplicate-row, and infinite-value checks. |
| `GET /api/dataset/failure-distribution/{record_id}` | Overall and per-mode failure counts. |

Prediction JSON fields are `air_temperature`, `process_temperature`, `rotational_speed`, `torque`, and `tool_wear`; `product_type` accepts `L`, `M`, or `H`. `equipment_id` is optional, but when supplied it must refer to an equipment row already in the database. This repository does not include an API for creating equipment.

## Tests

Run backend tests from the repository root:

```bash
cd backend
python -m pytest -q
```

Frontend checks are `bun run lint` and `bun run build` from `frontend/industrialguard-frontend`.

## Deployment and readiness

There are no container, infrastructure, or CI deployment manifests in this repository. For a network-accessible backend deployment, run Uvicorn from `backend` behind an appropriately configured HTTPS reverse proxy, for example:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

Build the frontend with the deployed API URL set as `VITE_BACKEND_URL`, then serve the generated `dist/` directory using a static web server. Configure `CORS_ORIGINS` for the actual frontend origin and configure a persistent `DATABASE_URL` and model artifacts for the target environment.

**Deployment readiness: prototype/demo only, not production-ready for industrial use.** The repository has no authentication or authorization, no live sensor ingestion, no equipment-creation workflow, no production deployment configuration, and no database migration system. The upload endpoint also lacks a declared multipart dependency in the requirements file. Before any production or industrial deployment, address those operational gaps, secure and test the deployment environment, and validate models against representative real-world data and applicable safety requirements.
