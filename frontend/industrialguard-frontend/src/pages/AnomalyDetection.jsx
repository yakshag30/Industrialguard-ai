import React, { useState, useEffect } from "react";
import { apiGet } from "../apiService";
import Card from "../components/Card";
import EmptyState from "../components/EmptyState";

export default function AnomalyDetection() {
  const [anomalies, setAnomalies] = useState([]);
  const [modelInfo, setModelInfo] = useState(null);

  useEffect(() => {
    async function load() {
      try {
        const res = await apiGet("/api/anomalies?limit=10");
        setAnomalies(res.anomalies || []);
        const ov = await apiGet("/api/ml/overview");
        setModelInfo(ov.report?.anomaly_detection || null);
      } catch (e) {
        console.error(e);
      }
    }
    load();
  }, []);

  const hasData = anomalies.length > 0 || modelInfo !== null;

  return (
    <section style={{ padding: "2rem" }}>
      {hasData ? (
        <>
          <h2>Anomaly Detection</h2>
          {modelInfo && (
            <Card title="Isolation‑Forest Model">
              <table>
                <tbody>
                  <tr><td>Decision threshold</td><td>{modelInfo.threshold?.toFixed(4)}</td></tr>
                  <tr><td>Contamination</td><td>{modelInfo.contamination}</td></tr>
                  <tr><td>Precision vs failure label</td><td>{modelInfo.precision_vs_failure_label}</td></tr>
                  <tr><td>Recall vs failure label</td><td>{modelInfo.recall_vs_failure_label}</td></tr>
                  <tr><td>F1 vs failure label</td><td>{modelInfo.f1_vs_failure_label}</td></tr>
                </tbody>
              </table>
              <p style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>{modelInfo.note}</p>
            </Card>
          )}

          <Card title="Anomaly Events">
            {anomalies.length === 0 ? (
              <EmptyState
                title="No anomalies detected"
                description="No anomaly events have been recorded yet. New events will appear here when sensor readings exceed the model threshold."
              />
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Equipment</th>
                    <th>Score</th>
                    <th>Status</th>
                    <th>Detected At</th>
                  </tr>
                </thead>
                <tbody>
                  {anomalies.map((a) => (
                    <tr key={a.anomaly_id}>
                      <td>{a.anomaly_id}</td>
                      <td>{a.equipment_name || a.equipment_id}</td>
                      <td>{(a.anomaly_score ?? 0).toFixed(3)}</td>
                      <td>
                        <span className={`badge ${a.anomaly_status === "anomaly" ? "badge-coral" : "badge-green"}`}>
                          {a.anomaly_status}
                        </span>
                      </td>
                      <td>{a.detected_at ? new Date(a.detected_at).toLocaleString() : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>
        </>
      ) : (
        <EmptyState
          title="Anomaly Detection"
          description="No anomaly data available. The model may still be training or the backend is still loading."
        />
      )}
    </section>
  );
}