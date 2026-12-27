import React, { useState, useEffect } from "react";
import { apiGet } from "../apiService";
import Card from "../components/Card";
import EmptyState from "../components/EmptyState";

export default function FailureModeAnalysis() {
  const [modeMetrics, setModeMetrics] = useState({});
  const [auditModes, setAuditModes] = useState({});

  useEffect(() => {
    async function load() {
      try {
        const ov = await apiGet("/api/ml/overview");
        setModeMetrics(ov.report?.failure_mode_classification || {});
        setAuditModes(ov.report?.audit?.failure_modes || {});
      } catch (e) {
        console.error(e);
      }
    }
    load();
  }, []);

  const modes = Object.keys(modeMetrics);
  const hasData = modes.length > 0 || Object.keys(auditModes).length > 0;

  return (
    <section style={{ padding: "2rem" }}>
      {hasData ? (
        <>
          <h2>Failure Mode Analysis</h2>
          <Card title="Failure Mode Classification Metrics">
            {modes.length === 0 ? (
              <p>No failure mode metrics available.</p>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>Mode</th>
                    <th>Accuracy</th>
                    <th>Precision</th>
                    <th>Recall</th>
                    <th>F1</th>
                    <th>ROC‑AUC</th>
                  </tr>
                </thead>
                <tbody>
                  {modes.map((m) => {
                    const d = modeMetrics[m];
                    return (
                      <tr key={m}>
                        <td>{m}</td>
                        <td>{(d.accuracy * 100).toFixed(1)}%</td>
                        <td>{d.precision?.toFixed(3)}</td>
                        <td>{d.recall?.toFixed(3)}</td>
                        <td>{d.f1?.toFixed(3)}</td>
                        <td>{d.roc_auc?.toFixed(3)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            )}
          </Card>

          <Card title="Failure Mode Occurrences (Dataset Audit)">
            {Object.keys(auditModes).length === 0 ? (
              <p>No audit counts available.</p>
            ) : (
              <ul>
                {Object.entries(auditModes).map(([mode, counts]) => (
                  <li key={mode}>
                    <strong>{mode}</strong>: {counts["1"] ?? 0} positive cases / {counts["0"] ?? 0} negative cases
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </>
      ) : (
        <EmptyState
          title="Failure Mode Analysis"
          description="No failure mode data available. The dataset may be empty or the backend is still loading."
        />
      )}
    </section>
  );
}