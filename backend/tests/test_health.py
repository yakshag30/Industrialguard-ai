import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "application" in data
    assert "api_version" in data
    assert data["database_status"] == "connected"


def test_health_endpoint_reports_database_disconnected(monkeypatch):
    class BrokenSession:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def execute(self, _statement):
            raise RuntimeError("postgresql://user:secret@host/database")

    monkeypatch.setattr("routes.health.SessionLocal", BrokenSession)

    response = client.get("/api/health")

    assert response.status_code == 503
    assert response.json()["status"] == "unhealthy"
    assert response.json()["database_status"] == "disconnected"
    assert response.json()["error"] == {
        "code": "database_unavailable",
        "message": "The database connectivity check failed.",
    }
    assert "secret" not in response.text
    assert "postgresql://" not in response.text


def test_dataset_upload_route_is_registered_with_multipart_schema():
    schema = app.openapi()
    upload = schema["paths"]["/api/dataset/upload"]["post"]

    assert "multipart/form-data" in upload["requestBody"]["content"]