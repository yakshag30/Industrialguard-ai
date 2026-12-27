import React, { useState, useEffect } from "react";
import { apiGet, apiPost } from "../apiService";
import Card from "../components/Card";
import EmptyState from "../components/EmptyState";

export default function FailurePrediction() {
  const [form, setForm] = useState({
    product_type: "L",
    air_temperature: 300,
    process_temperature: 310,
    rotational_speed: 1500,
    torque: 50,
    tool_wear: 100,
    equipment_id: 1,
  });
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState(null);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm({ ...form, [name]: value });
  };

  const handlePredict = async (e) => {
    e.preventDefault();
    setError(null);
    try {
      const payload = {
        product_type: form.product_type,
        air_temperature: Number(form.air_temperature),
        process_temperature: Number(form.process_temperature),
        rotational_speed: Number(form.rotational_speed),
        torque: Number(form.torque),
        tool_wear: Number(form.tool_wear),
        equipment_id: form.equipment_id ? Number(form.equipment_id) : null,
      };
      const res = await apiPost("/api/predictions/failure", payload);
      setResult(res);
      const hist = await apiGet("/api/predictions/history?limit=5");
      setHistory(hist.predictions || []);
    } catch (err) {
      setError(
        err?.message
          ? `Prediction request failed: ${err.message}`
          : "Prediction request failed. Check the backend and input values."
      );
      console.error(err);
    }
  };

  useEffect(() => {
    async function load() {
      try {
        const hist = await apiGet("/api/predictions/history?limit=5");
        setHistory(hist.predictions || []);
      } catch (e) {
        console.error(e);
      }
    }
    load();
  }, []);

  const predictedClass =
    result?.predicted_class !== undefined
      ? Number(result.predicted_class)
      : result?.predicted_status === "failure"
      ? 1
      : 0;
  const isFailure = predictedClass === 1;
  const status = result ? (isFailure ? "failure" : "no failure") : "—";
  const probability = result?.failure_probability ?? result?.probability;
  const mode = result ? result.predicted_failure_mode || "—" : "—";

  return (
    <section style={{ padding: "2rem" }}>
      <h2>Failure Prediction</h2>
      <Card title="Prediction Form">
        <form onSubmit={handlePredict}>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "0.75rem" }}>
            <label>
              Product Type
              <select name="product_type" value={form.product_type} onChange={handleChange}>
                <option value="L">L (low variant)</option>
                <option value="M">M (medium variant)</option>
                <option value="H">H (high variant)</option>
              </select>
            </label>
            <label>
              Air Temperature (K)
              <input type="number" step="0.1" name="air_temperature" value={form.air_temperature} onChange={handleChange} />
            </label>
            <label>
              Process Temperature (K)
              <input type="number" step="0.1" name="process_temperature" value={form.process_temperature} onChange={handleChange} />
            </label>
            <label>
              Rotational Speed
              <input type="number" step="1" name="rotational_speed" value={form.rotational_speed} onChange={handleChange} />
            </label>
            <label>
              Torque
              <input type="number" step="0.1" name="torque" value={form.torque} onChange={handleChange} />
            </label>
            <label>
              Tool Wear
              <input type="number" step="1" name="tool_wear" value={form.tool_wear} onChange={handleChange} />
            </label>
            <label>
              Equipment ID
              <input type="number" name="equipment_id" value={form.equipment_id} onChange={handleChange} />
            </label>
          </div>
          <button type="submit" className="btn btn-primary" style={{ marginTop: "1rem" }}>
            Predict
          </button>
        </form>
      </Card>

      {error && (
        <Card title="Error">
          <p style={{ color: "var(--status-coral)" }}>{error}</p>
        </Card>
      )}

      {result && (
        <Card title="Prediction Result">
          <table>
            <tbody>
              <tr><td>Status</td><td><span className={`badge ${isFailure ? "badge-coral" : "badge-green"}`}>{status}</span></td></tr>
              <tr><td>Failure probability</td><td>{probability != null ? `${(Number(probability) * 100).toFixed(2)}%` : "—"}</td></tr>
              <tr><td>Predicted failure mode</td><td>{mode}</td></tr>
              <tr><td>Risk category</td><td><span className={`badge ${result.risk_category === "high" ? "badge-coral" : result.risk_category === "medium" ? "badge-amber" : "badge-green"}`}>{result.risk_category ?? "—"}</span></td></tr>
              <tr><td>Model</td><td>{result.model_name ?? "—"}</td></tr>
              <tr><td>Model version</td><td>{result.model_version ?? "—"}</td></tr>
            </tbody>
          </table>
        </Card>
      )}

      <Card title="Prediction History">
        {history.length === 0 ? (
          <EmptyState
            title="No predictions yet"
            description="Enter sensor values above and click Predict to create the first prediction."
          />
        ) : (
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Equipment</th>
                <th>Status</th>
                <th>Probability</th>
                <th>Failure Mode</th>
                <th>Model</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              {history.map((h) => (
                <tr key={h.prediction_id}>
                  <td>{h.prediction_id}</td>
                  <td>{h.equipment_name || h.equipment_id}</td>
                  <td>{h.predicted_status}</td>
                  <td>{h.failure_probability != null ? Number(h.failure_probability).toFixed(3) : "—"}</td>
                  <td>{h.predicted_failure_mode || "—"}</td>
                  <td>{h.model_version || "—"}</td>
                  <td>{h.created_at ? new Date(h.created_at).toLocaleString() : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </section>
  );
}