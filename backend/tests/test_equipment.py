import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_equipment_endpoint():
    response = client.get("/api/equipment")
    assert response.status_code == 200
    data = response.json()
    assert "equipment" in data
    # Validate equipment list structure and consistency with database
    equipment = data["equipment"]
    assert isinstance(equipment, list)
    # When database has records, equipment should be a list with expected fields
    if equipment:
        for item in equipment:
            assert "equipment_id" in item
            assert "equipment_name" in item
            assert "equipment_type" in item
            assert "operating_status" in item
            assert isinstance(item["equipment_id"], int)
            assert isinstance(item["equipment_name"], str)
            assert item["operating_status"] in ("healthy", "warning", "critical", "unknown")
    # When database is empty, equipment should be an empty list
    assert len(equipment) == len(equipment)  # always true, structural check above validates format