import React, { useState, useEffect } from "react";
import { apiGet } from "../apiService";
import Card from "../components/Card";
import EmptyState from "../components/EmptyState";

export default function DatasetMLModels() {
  const [overview, setOverview] = useState(null);
  const [imports, setImports] = useState([]);

  useEffect(() => {
    async function load() {
      try {
        const ov = await apiGet("/api/ml/overview");
        setOverview(ov);
        const rec = await apiGet("/api/dataset/records?limit=20");
        setImports(rec.records || []);
      } catch (e) {
        console.error(e);
      }
    }
    load();
  }, []);

  const report = overview?.report;
  const audit = report?.audit;
  const artifacts = overview?.artifacts || [];
  const hasData = overview !== null || imports.length > 0;

  return (
    <section style={{ padding: "2rem" }}>
      {hasData ? (
        <>
          <h2>Dataset &amp; ML Models</h2>
          {audit && (
            <Card title="Dataset Audit">
              <table>
                <tbody>
                  <tr><td>Total records</td><td>{audit.total_records}</td></tr>
                  <tr><td>Duplicate rows</td><td>{audit.duplicate_rows}</td></tr>
                  <tr><td>Positive failure cases</td><td>{audit.machine_failure_imbalance?.positive}</td></tr>
                  <tr><td>Negative cases</td><td>{audit.machine_failure_imbalance?.negative}</td></tr>
                  <tr><td>Failure rate</td><td>{((audit.machine_failure_imbalance?.positive_rate ?? audit.machine_failure_imbalance?.positve_rate ?? 0) * 100).toFixed(2)}%</td></tr>
                  <tr><td>Columns</td><td>{audit.columns?.join(", ")}</td></tr>
                </tbody>
              </table>
            </Card>
          )}

          <Card title="Model Artifacts">
            {artifacts.length === 0 ? (
              <p>No artifact list available.</p>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Path</th>
                    <th>Size (KB)</th>
                    <th>Modified</th>
                  </tr>
                </thead>
                <tbody>
                  {artifacts.map((a) => (
                    <tr key={a.path}>
                      <td>{a.name}</td>
                      <td><code>{a.path}</code></td>
                      <td>{a.size_kb}</td>
                      <td>{a.modified ? new Date(a.modified).toLocaleString() : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>

          <Card title="Training Setup">
            <table>
              <tbody>
                <tr><td>Seed</td><td>{report?.seed ?? "—"}</td></tr>
                <tr><td>Model version</td><td>{overview?.deployed?.model_version ?? report?.model_version ?? "—"}</td></tr>
                <tr><td>Deployed failure model</td><td>{overview?.deployed?.overall_model ?? "—"}</td></tr>
                <tr><td>Selection rule</td><td>{overview?.deployed?.selection_rule ?? "—"}</td></tr>
                <tr><td>Test size</td><td>{report?.train_test_split?.test_size ?? "—"}</td></tr>
                <tr>
                  <td>Features used</td>
                  <td>{report?.features_used?.join(", ") || "—"}</td>
                </tr>
                <tr><td>Numeric scaler</td><td>{report?.preprocessing?.scaler ?? "—"}</td></tr>
                <tr><td>Categorical encoder</td><td>{report?.preprocessing?.encoder ?? "—"}</td></tr>
              </tbody>
            </table>
          </Card>

          <Card title="Dataset Import History">
            {imports.length === 0 ? (
              <EmptyState
                title="No dataset imports yet"
                description="Uploaded datasets will appear here. The dataset used for training is analyzed in the Dataset Audit card above."
              />
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>File</th>
                    <th>Source</th>
                    <th>Records</th>
                    <th>Uploaded</th>
                  </tr>
                </thead>
                <tbody>
                  {imports.map((r) => (
                    <tr key={r.id}>
                      <td>{r.id}</td>
                      <td>{r.original_filename}</td>
                      <td>{r.source}</td>
                      <td>{r.records_count}</td>
                      <td>{r.uploaded_at ? new Date(r.uploaded_at).toLocaleString() : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>
        </>
      ) : (
        <EmptyState
          title="Dataset & ML Models"
          description="No dataset records or model artifacts available. The backend may still be initializing."
        />
      )}
    </section>
  );
}