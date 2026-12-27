from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

SENSOR = {
    "air_temperature": 300.0,
    "process_temperature": 310.0,
    "rotational_speed": 1500,
    "torque": 50.0,
    "tool_wear": 100,
}


def test_ml_overview_uses_deployed_version():
    response = client.get("/api/ml/overview")
    assert response.status_code == 200
    data = response.json()
    deployed = data["deployed"]
    assert deployed["overall_model"] in ("LogisticRegression", "RandomForest", "GradientBoosting", "XGBoost")
    assert deployed["model_version"]
    report = data["report"]
    assert report["model_version"] == deployed["model_version"]
    assert "positive_rate" in report["audit"]["machine_failure_imbalance"]
    assert data["artifacts"], "expected at least one model artifact"


def test_failure_prediction_accepts_product_type():
    response = client.post("/api/predictions/failure", json={**SENSOR, "product_type": "H"})
    assert response.status_code == 200
    data = response.json()
    assert data["predicted_class"] in (0, 1)
    assert data["risk_category"] in ("low", "medium", "high")
    assert data["model_name"]
    assert data["model_version"] and "@" in data["model_version"]


def test_failure_prediction_rejects_invalid_product_type():
    response = client.post("/api/predictions/failure", json={**SENSOR, "product_type": "X"})
    assert response.status_code == 422


def test_failure_prediction_rejects_unknown_equipment():
    response = client.post(
        "/api/predictions/failure", json={**SENSOR, "product_type": "L", "equipment_id": 999999}
    )
    assert response.status_code == 404


def test_failure_modes_and_anomaly_use_deployed_models():
    modes = client.post("/api/predictions/failure-modes", json={**SENSOR, "product_type": "L"})
    assert modes.status_code == 200
    body = modes.json()
    assert set(body) == {"TWF", "HDF", "PWF", "OSF", "RNF"}
    for result in body.values():
        assert result["predicted_class"] in (0, 1)
        assert 0.0 <= result["probability"] <= 1.0

    anomaly = client.post("/api/predictions/anomaly", json={**SENSOR, "product_type": "L"})
    assert anomaly.status_code == 200
    a = anomaly.json()
    assert a["anomaly_status"] in ("normal", "anomaly")
    overview = client.get("/api/ml/overview").json()
    assert a["threshold"] == overview["report"]["anomaly_detection"]["threshold"]


def test_combined_assessment_returns_all_sections():
    response = client.post("/api/predictions/combined", json={**SENSOR, "product_type": "M"})
    assert response.status_code == 200
    data = response.json()
    assert data["failure"]["predicted_class"] in (0, 1)
    assert set(data["failure_modes"]) == {"TWF", "HDF", "PWF", "OSF", "RNF"}
    assert data["anomaly"]["anomaly_status"] in ("normal", "anomaly")
    assert data["failure"]["model_version"] == data["failure"]["model_name"] + "@" + overview_version(data)


def overview_version(data):
    # model_version format is "<model>@<version>"
    return data["failure"]["model_version"].split("@", 1)[1]
