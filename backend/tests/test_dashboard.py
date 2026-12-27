import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_dashboard_summary():
    response = client.get("/api/dashboard/summary")
    assert response.status_code == 200
    data = response.json()
    # Validate structure and consistency with database
    assert "total_equipment" in data
    assert "healthy_equipment" in data
    assert "warning_equipment" in data
    assert "critical_equipment" in data
    assert "active_anomalies" in data
    assert "recorded_predictions" in data
    # When database has records, totals must be consistent:
    # total == healthy + warning + critical
    assert data["total_equipment"] == data["healthy_equipment"] + data["warning_equipment"] + data["critical_equipment"]
    # All counts must be non-negative integers
    for key in ("total_equipment", "healthy_equipment", "warning_equipment", "critical_equipment", "active_anomalies", "recorded_predictions"):
        assert isinstance(data[key], int)
        assert data[key] >= 0
    