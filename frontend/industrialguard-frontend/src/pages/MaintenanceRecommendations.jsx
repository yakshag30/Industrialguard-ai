import React, { useState, useEffect } from "react";
import { apiGet } from "../apiService";
import Card from "../components/Card";
import EmptyState from "../components/EmptyState";

export default function MaintenanceRecommendations() {
  const [recs, setRecs] = useState([]);

  useEffect(() => {
    async function load() {
      try {
        const res = await apiGet("/api/maintenance-recommendations?limit=20");
        setRecs(res.recommendations || []);
      } catch (e) {
        console.error(e);
      }
    }
    load();
  }, []);

  const hasData = recs.length > 0;
  const pending = recs.filter((r) => r.recommendation_status === "pending").length;
  const highRisk = recs.filter((r) => r.risk_category === "high").length;

  const riskBadge = (risk) =>
    risk === "high" ? "badge-coral" : risk === "medium" ? "badge-amber" : "badge-green";

  return (
    <section style={{ padding: "2rem" }}>
      {hasData ? (
        <>
          <h2>Maintenance Recommendations</h2>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
              gap: "1rem",
              marginBottom: "1rem",
            }}
          >
            <div className="card">
              <div className="kpi"><span className="label">Total recommendations</span><span className="value">{recs.length}</span></div>
            </div>
            <div className="card">
              <div className="kpi"><span className="label">Pending</span><span className="value">{pending}</span></div>
            </div>
            <div className="card">
              <div className="kpi"><span className="label">High risk</span><span className="value">{highRisk}</span></div>
            </div>
          </div>

          <Card title="Recommendations">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Equipment</th>
                  <th>Predicted Issue</th>
                  <th>Risk</th>
                  <th>Recommended Action</th>
                  <th>Status</th>
                  <th>Created</th>
                </tr>
              </thead>
              <tbody>
                {recs.map((m) => (
                  <tr key={m.recommendation_id}>
                    <td>{m.recommendation_id}</td>
                    <td>{m.equipment_name || m.equipment_id}</td>
                    <td>{m.predicted_issue}</td>
                    <td><span className={`badge ${riskBadge(m.risk_category)}`}>{m.risk_category}</span></td>
                    <td>{m.recommended_action}</td>
                    <td><span className="badge badge-violet">{m.recommendation_status}</span></td>
                    <td>{m.created_at ? new Date(m.created_at).toLocaleString() : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </>
      ) : (
        <EmptyState
          title="Maintenance Recommendations"
          description="No maintenance recommendations yet. A recommendation is created when Failure Prediction records a high-risk or failure result."
        />
      )}
    </section>
  );
}
