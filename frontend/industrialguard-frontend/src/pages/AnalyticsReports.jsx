import React, { useState, useEffect } from "react";
import { apiGet } from "../apiService";
import Card from "../components/Card";
import BarChart from "../components/BarChart";
import Sparkline from "../components/Sparkline";
import EmptyState from "../components/EmptyState";

export default function AnalyticsReports() {
  const [failureModes, setFailureModes] = useState([]);
  const [modelScores, setModelScores] = useState([]);
  const [sensorTrend, setSensorTrend] = useState([]);

  useEffect(() => {
    async function load() {
      try {
        const ov = await apiGet("/api/ml/overview");
        const modes = ov.report?.audit?.failure_modes || {};
        setFailureModes(
          Object.entries(modes).map(([label, counts]) => ({
            label,
            value: counts["1"] ?? 0,
          }))
        );
        const models = ov.report?.model_comparison || {};
        setModelScores(
          Object.entries(models).map(([label, m]) => ({
            label,
            value: Number((m.roc_auc * 100).toFixed(1)),
          }))
        );
        const rs = await apiGet("/api/sensor-readings?limit=50");
        const rows = rs.readings || [];
        const temps = rows.map((r) => r.air_temperature).reverse();
        setSensorTrend(temps);
      } catch (e) {
        console.error(e);
      }
    }
    load();
  }, []);

  const hasData = failureModes.length > 0 || modelScores.length > 0 || sensorTrend.length > 0;

  return (
    <section style={{ padding: "2rem" }}>
      {hasData ? (
        <>
          <h2>Analytics &amp; Reports</h2>
          <Card title="Failure Mode Distribution (positive cases)">
            {failureModes.length === 0 ? (
              <p>No failure data.</p>
            ) : (
              <BarChart data={failureModes} />
            )}
          </Card>

          <Card title="Model ROC‑AUC (%)">
            {modelScores.length === 0 ? (
              <p>No model scores.</p>
            ) : (
              <BarChart data={modelScores} />
            )}
          </Card>

          <Card title="Recent Sensor Trend (Air Temperature, K)">
            {sensorTrend.length < 2 ? (
              <p>No trend data.</p>
            ) : (
              <Sparkline points={sensorTrend} width={600} height={80} />
            )}
          </Card>
        </>
      ) : (
        <EmptyState
          title="Analytics &amp; Reports"
          description="No analytics data available. The dataset may be empty or the backend is still loading."
        />
      )}
    </section>
  );
}