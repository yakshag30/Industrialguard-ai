# IndustrialGuard AI

IndustrialGuard AI is a predictive-maintenance demonstration built around the **AI4I 2020 synthetic benchmark dataset**. It provides a web dashboard and API for machine-failure classification, failure-mode classification, and anomaly scoring. The dataset is synthetic, and this project does not connect to industrial hardware or receive live telemetry. Predictions are demonstrations, not operational or safety advice.

## Architecture and features

- **Frontend:** React 19, Vite 8, React Router, Framer Motion, and Three.js/React Three Fiber. The 3D machine view is a visualization, not a connected digital twin.
- **Backend:** Python, FastAPI, and Uvicorn; SQLAlchemy persistence with SQLite by default.
- **Models:** Versioned scikit-learn and XGBoost joblib pipelines, plus an Isolation Forest anomaly model.
- **Dashboard:** Overview, equipment, failure prediction, failure-mode analysis, anomaly, maintenance recommendation, analytics, dataset/model, settings, and stored sensor-reading views.
- **Dataset tools:** Backend CSV upload and inspection endpoints. The routed dataset/model screen shows model reports, artifacts, and import history; the separate `DatasetManagement.jsx` component is not routed and its upload control is a stub.

The live-sensor screen polls stored sensor readings every five seconds. The repository has no sensor simulator, telemetry connector, or application endpoint that creates those readings, so the screen has no live data source and may remain empty.

## Dataset and models

The UCI [AI4I 2020 Predictive Maintenance Dataset](https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset) is **synthetic**, not collected from physical industrial equipment. It contains product type, temperatures, rotational speed, torque, tool wear, an overall machine-failure label, and five failure-mode labels: `TWF`, `HDF`, `PWF`, `OSF`, and `RNF`.

`data/raw/ai4i2020.csv` is the canonical training input. `data/raw/ai4i2020_dc6630cd.csv` is a byte-identical duplicate; training scripts use the canonical file.

The checked-in model version is `v2026.12.27`: Logistic Regression, Random Forest, Gradient Boosting, and XGBoost overall-failure pipelines; one logistic-regression pipeline per failure mode; and an Isolation Forest anomaly pipeline. The API selects the overall model by highest reported PR-AUC among models with recall of at least 0.6, breaking ties by ROC-AUC. The checked-in report selects XGBoost. These benchmark results do not establish real-world performance. Risk labels are simple probability bands, not calibrated operational risk scores. An anomaly is a deviation from normal data, not a confirmed failure.

The API reads the version selected by `MODEL_VERSION` (default `v2026.12.27`). If that version folder or its report is unavailable, model lookup falls back to legacy artifacts under `backend/models/`. Each failure-mode prediction requires its own model: if one is missing, fails to load, or fails during inference, the affected request returns HTTP 503 with a structured error identifying the mode and reason. No class-0 substitute or prediction from another model is returned.

To train a complete model version, run from `backend` and choose a new, unused `IG_MODEL_VERSION`; training refuses to overwrite a non-empty version folder:

```powershell
$env:IG_MODEL_VERSION = "vNEXT"
python phase3_ml.py
```

On macOS or Linux, set the environment variable with `export IG_MODEL_VERSION=vNEXT` before running `python phase3_ml.py`. The separate `train_anomaly_model.py` helper uses `MODEL_VERSION` from `backend/.env` and also refuses to overwrite existing artifacts.

## Requirements and local setup

- Python 3.11 or newer.
- Bun, or a Node.js version supported by Vite 8.
- Git to clone the repository.

Create and install the backend environment from the repository root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python main.py
```

On macOS/Linux, activate with `source .venv/bin/activate` and copy the configuration with `cp .env.example .env`. Copying `.env.example` is optional when defaults are suitable. The API runs at `http://127.0.0.1:8000`; interactive API documentation is at `/docs`. `python-multipart` is pinned in `backend/requirements.txt` for the multipart dataset upload route.

In another terminal, start the frontend from the repository root:

```powershell
cd frontend/industrialguard-frontend
bun install
Copy-Item .env.example .env
bun run dev
```

Vite serves the development frontend at `http://127.0.0.1:5173`. Frontend `.env` setup is optional when the API uses its default URL. Run `bun run lint` for linting and `bun run build` to create the production bundle in `dist/`. Set `VITE_BACKEND_URL` before building for deployment; Vite embeds it at build time.

## Configuration

| Variable | Location | Purpose |
|---|---|---|
| `APP_NAME` | `backend/.env` | API application name; default `IndustrialGuard AI`. |
| `APP_VERSION` | `backend/.env` | API version; default `0.1.0`. |
| `DATABASE_URL` | `backend/.env` | SQLAlchemy connection URL; defaults to `sqlite:///./industrialguard.db` relative to the backend working directory. |
| `CORS_ORIGINS` | `backend/.env` | Comma-separated allowed browser origins. |
| `MODEL_VERSION` | `backend/.env` | Model version used by the API and standalone anomaly-training helper; default `v2026.12.27`. |
| `BACKEND_URL` | `backend/.env` | Declared backend setting; the frontend API base URL is configured with `VITE_BACKEND_URL`. |
| `VITE_BACKEND_URL` | Frontend `.env` | API base URL; defaults to `http://127.0.0.1:8000`. |
| `IG_MODEL_VERSION` | Training process | New output version folder for `phase3_ml.py`. |

Do not commit `.env` files or local database files.

## API

All endpoints use the `/api` prefix. The running API's `/docs` page provides its OpenAPI schema.

| Method and path | Purpose |
|---|---|
| `GET /api/health` | Database-checked health; returns HTTP 503 when the database check fails. |
| `GET /api/system/info` | Application and module information. |
| `GET /api/equipment` | List equipment rows. |
| `GET /api/dashboard/summary` | Database-backed equipment, anomaly, and prediction counts. |
| `POST /api/predictions/failure` | Overall failure prediction; saves history and may create a recommendation when an existing equipment ID is supplied. |
| `POST /api/predictions/failure-modes` | Independent predictions for the five failure modes; unavailable required models produce structured HTTP 503 errors. |
| `POST /api/predictions/anomaly` | Isolation Forest anomaly score; saves an event when an existing equipment ID is supplied. |
| `POST /api/predictions/combined` | Combined overall, failure-mode, and anomaly assessment. |
| `GET /api/predictions/history` | Prediction history; optional `equipment_id` and `limit`. |
| `GET /api/sensor-readings` | Stored readings; optional `equipment_id` and `limit`. No application route currently populates readings. |
| `GET /api/anomalies` | Stored anomaly events; optional `equipment_id` and `limit`. |
| `GET /api/maintenance-recommendations` | Stored recommendations; optional `equipment_id` and `limit`. |
| `GET /api/ml/overview` | Active model report, discovered artifacts, and dataset-import metadata. |
| `GET /api/dataset/records` | Dataset-import records. |
| `POST /api/dataset/upload` | Multipart CSV upload using the AI4I schema. |
| `GET /api/dataset/status/{record_id}` | Dataset-import metadata. |
| `GET /api/dataset/summary/{record_id}` | Imported dataset dimensions and missing-value count. |
| `GET /api/dataset/validation/{record_id}` | Required-column, duplicate-row, and infinite-value checks. |
| `GET /api/dataset/failure-distribution/{record_id}` | Overall and failure-mode counts. |

Prediction requests accept `air_temperature`, `process_temperature`, `rotational_speed`, `torque`, and `tool_wear`, plus `product_type` (`L`, `M`, or `H`). `equipment_id` is optional, but must refer to an existing equipment row when provided. There is no API endpoint for creating equipment.

## Testing

Run the backend test suite from the repository root:

```powershell
cd backend
python -m pytest -q
```

Run frontend checks from `frontend/industrialguard-frontend` with `bun run lint` and `bun run build`.

## Deployment and readiness

The repository does not include container, infrastructure, or CI deployment manifests. For a deployment, run the backend behind an HTTPS reverse proxy and serve the built frontend from a static web server. For example, start Uvicorn from `backend` with:

```powershell
uvicorn main:app --host 0.0.0.0 --port 8000
```

Set `VITE_BACKEND_URL` before building the frontend, configure `CORS_ORIGINS` for the deployed frontend origin, and provide a persistent `DATABASE_URL` and the selected model artifacts.

**Readiness: prototype/demo only; not ready for industrial production.** There is no authentication or authorization, live sensor ingestion, equipment-creation workflow, production deployment configuration, or database migration system. The dataset is synthetic, and models have not been established as suitable for real industrial operation. Before production use, address these operational gaps and validate the system and models against representative real-world data and applicable safety requirements.
