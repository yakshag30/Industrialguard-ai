import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import config
from database import Base, engine, SessionLocal

from routes import health, system, equipment, dashboard
from routes.dataset import router as dataset_router
from routes.predictions import router as predictions_router
from routes.monitoring import router as monitoring_router

# Create database tables (Phase 1 – simple SQLite)
Base.metadata.create_all(bind=engine)

app = FastAPI(title=config.APP_NAME, version=config.APP_VERSION)

# CORS – only the listed local frontend origins may call the API.
# Override with CORS_ORIGINS (comma-separated) in backend/.env.
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(health.router)
app.include_router(system.router)
app.include_router(equipment.router)
app.include_router(dashboard.router)
app.include_router(dataset_router)
app.include_router(predictions_router)
app.include_router(monitoring_router)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)