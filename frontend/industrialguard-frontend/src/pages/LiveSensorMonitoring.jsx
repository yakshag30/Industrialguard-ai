import React, { useState, useEffect } from "react";
import { apiGet } from "../apiService";
import Card from "../components/Card";
import EmptyState from "../components/EmptyState";

export default function LiveSensorMonitoring() {
  const [readings, setReadings] = useState([]);
  const [lastUpdated, setLastUpdated] = useState(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const res = await apiGet("/api/sensor-readings?limit=5");
        if (cancelled) return;
        setReadings(res.readings || []);
        setLastUpdated(new Date());
      } catch (e) {
        console.error(e);
      }
    }
    load();
    const interval = setInterval(load, 5000);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, []);

  const latest = readings[0] || null;

  return (
    <section style={{ padding: "2rem" }}>
      <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", flexWrap: "wrap" }}>
        <h2 style={{ marginRight: "0.5rem" }}>Live Sensor Monitoring</h2>
        <span className="badge badge-cyan pulse">simulated</span>
        {lastUpdated && (
          <span style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
            Last refreshed: {lastUpdated.toLocaleTimeString()}
          </span>
        )}
      </div>

      {latest ? (
        <>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
              gap: "1rem",
              marginBottom: "1rem",
            }}
          >
            <div className="card">
              <div className="kpi"><span className="label">Air temp (K)</span><span className="value">{latest.air_temperature}</span></div>
            </div>
            <div className="card">
              <div className="kpi"><span className="label">Process temp (K)</span><span className="value">{latest.process_temperature}</span></div>
            </div>
            <div className="card">
              <div className="kpi"><span className="label">Speed (RPM)</span><span className="value">{latest.rotational_speed}</span></div>
            </div>
            <div className="card">
              <div className="kpi"><span className="label">Torque (Nm)</span><span className="value">{latest.torque}</span></div>
            </div>
            <div className="card">
              <div className="kpi"><span className="label">Tool wear (min)</span><span className="value">{latest.tool_wear}</span></div>
            </div>
          </div>

          <Card title="Latest Reading">
            <table>
              <tbody>
                <tr><td>Reading ID</td><td>{latest.reading_id}</td></tr>
                <tr><td>Equipment ID</td><td>{latest.equipment_id}</td></tr>
                <tr><td>Recorded At</td><td>{new Date(latest.recorded_at).toLocaleString()}</td></tr>
                <tr>
                  <td>Source</td>
                  <td><span className="badge badge-cyan">simulated</span></td>
                </tr>
              </tbody>
            </table>
          </Card>

          <Card title="Recent Readings">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Equipment</th>
                  <th>Air Temp (K)</th>
                  <th>Process Temp (K)</th>
                  <th>Speed</th>
                  <th>Torque</th>
                  <th>Tool Wear</th>
                  <th>Recorded At</th>
                </tr>
              </thead>
              <tbody>
                {readings.map((r) => (
                  <tr key={r.reading_id}>
                    <td>{r.reading_id}</td>
                    <td>{r.equipment_id}</td>
                    <td>{r.air_temperature}</td>
                    <td>{r.process_temperature}</td>
                    <td>{r.rotational_speed}</td>
                    <td>{r.torque}</td>
                    <td>{r.tool_wear}</td>
                    <td>{new Date(r.recorded_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>

          <p style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
            Polling the backend every 5 seconds. Data is simulated and no live IoT simulator is connected.
          </p>
        </>
      ) : (
        <EmptyState
          title="Live Sensor Monitoring"
          description="Waiting for the first sensor reading from the backend. The page will auto-update every 5 seconds."
        />
      )}
    </section>
  );
}
