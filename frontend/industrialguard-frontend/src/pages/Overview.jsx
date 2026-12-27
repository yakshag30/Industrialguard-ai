import React, { useState, useEffect } from "react";
import { apiGet } from "../apiService";
import Card from "../components/Card";
import KPI from "../components/KPI";
import EmptyState from "../components/EmptyState";

export default function Overview() {
  const [overview, setOverview] = useState(null);
  const [readings, setReadings] = useState([]);

  useEffect(() => {
    async function load() {
      try {
        const ov = await apiGet("/api/ml/overview");
        setOverview(ov);
        const rs = await apiGet("/api/sensor-readings?limit=5");
        setReadings(rs.readings || []);
      } catch (e) {
        console.error(e);
      }
    }
    load();
  }, []);

  const report = overview?.report;
  const audit = report?.audit;
  const models = report?.model_comparison || {};
  const bestModel = Object.entries(models).reduce(
    (best, [name, m]) => (!best || m.roc_auc > best.rocAuc ? { name, rocAuc: m.roc_auc, ...m } : best),
    null
  );
  const failureRate = audit
    ? ((
        audit.machine_failure_imbalance?.positive_rate ??
        audit.machine_failure_imbalance?.positve_rate ??
        0
      ) * 100).toFixed(2)
    : null;
  const deployed = overview?.deployed;

  const hasData = overview !== null || readings.length > 0;

  return (
    <section style={{ padding: "2rem" }}>
      {hasData ? (
        <>
          <h2>Overview Dashboard</h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "1rem", marginBottom: "1rem" }}>
            <div className="card">
              <KPI label="Dataset records" value={audit?.total_records ?? "—"} />
            </div>
            <div className="card">
              <KPI label="Failure rate" value={failureRate ? `${failureRate}%` : "—"} />
            </div>
            <div className="card">
              <KPI label="Best model ROC‑AUC" value={bestModel ? bestModel.rocAuc.toFixed(3) : "—"} />
            </div>
            <div className="card">
              <KPI label="Model artifacts" value={overview?.artifacts?.length ?? 0} />
            </div>
          </div>

          {bestModel && (
            <Card title={`Best model: ${bestModel.name}`}>
              <p>Accuracy: {bestModel.accuracy?.toFixed(3)}</p>
              <p>Precision: {bestModel.precision?.toFixed(3)}</p>
              <p>Recall: {bestModel.recall?.toFixed(3)}</p>
              <p>F1 score: {bestModel.f1?.toFixed(3)}</p>
              <p>ROC‑AUC: {bestModel.rocAuc?.toFixed(3)}</p>
              <p>PR‑AUC: {bestModel.pr_auc != null ? Number(bestModel.pr_auc).toFixed(3) : "—"}</p>
              {deployed && (
                <p>
                  Deployed for predictions: {deployed.overall_model} ({deployed.model_version})
                </p>
              )}
            </Card>
          )}

          <Card title="Recent Sensor Readings">
            {readings.length === 0 ? (
              <p>No recent readings.</p>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Equipment</th>
                    <th>Air Temp (K)</th>
                    <th>Process Temp (K)</th>
                    <th>Torque</th>
                    <th>Source</th>
                  </tr>
                </thead>
                <tbody>
                  {readings.map((r) => (
                    <tr key={r.reading_id}>
                      <td>{r.reading_id}</td>
                      <td>{r.equipment_id}</td>
                      <td>{r.air_temperature}</td>
                      <td>{r.process_temperature}</td>
                      <td>{r.torque}</td>
                      <td>
                        <span className="badge badge-cyan pulse">{r.data_source || "simulated"}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>
        </>
      ) : (
        <EmptyState
          title="Overview Dashboard"
          description="No data available. Check that the backend is running and API endpoints are responding."
        />
      )}
    </section>
  );
}