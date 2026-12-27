import os
from dotenv import load_dotenv

load_dotenv()

APP_NAME = os.getenv("APP_NAME", "IndustrialGuard AI")
APP_VERSION = os.getenv("APP_VERSION", "0.1.0")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./industrialguard.db")
BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
# Model version deployed by the prediction API (folder under backend/models/versions/)
MODEL_VERSION = os.getenv("MODEL_VERSION", "v2026.12.27")
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:4173,http://localhost:4173",
    ).split(",")
    if origin.strip()
]