from fastapi.testclient import TestClient

from main import app
from routes import predictions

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


def test_failure_modes_return_structured_unavailable_error_for_missing_model(monkeypatch):
    available = predictions.mode_pipelines.copy()
    available.pop("HDF", None)
    monkeypatch.setattr(predictions, "mode_pipelines", available)
    monkeypatch.setattr(predictions, "mode_load_errors", {"HDF": "missing"})

    response = client.post(
        "/api/predictions/failure-modes", json={**SENSOR, "product_type": "L"}
    )

    assert response.status_code == 503
    assert response.json()["detail"] == {
        "code": "failure_mode_prediction_unavailable",
        "mode": "HDF",
        "reason": "missing",
        "message": "Prediction for failure mode HDF is unavailable.",
    }


def test_failure_mode_loader_records_corrupt_model_without_stopping_startup(monkeypatch):
    def model_exists(path):
        return "logistic_TWF_pipeline.joblib" in path

    def load_model(path):
        if "logistic_TWF_pipeline.joblib" in path:
            raise ValueError("corrupt model")
        return None

    monkeypatch.setattr(predictions.os.path, "exists", model_exists)
    monkeypatch.setattr(predictions.joblib, "load", load_model)

    loaded, errors = predictions._load_failure_mode_pipelines()

    assert loaded == {}
    assert errors == {
        "TWF": "load_failed",
        "HDF": "missing",
        "PWF": "missing",
        "OSF": "missing",
        "RNF": "missing",
    }

    monkeypatch.setattr(predictions, "mode_pipelines", loaded)
    monkeypatch.setattr(predictions, "mode_load_errors", errors)
    response = client.post(
        "/api/predictions/failure-modes", json={**SENSOR, "product_type": "L"}
    )

    assert response.status_code == 503
    assert response.json()["detail"]["mode"] == "TWF"
    assert response.json()["detail"]["reason"] == "load_failed"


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
