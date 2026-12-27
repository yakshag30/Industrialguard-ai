import React, { useState, useEffect } from "react";
import { apiGet, BACKEND_URL } from "../apiService";
import Card from "../components/Card";
import EmptyState from "../components/EmptyState";

export default function Settings() {
  const [health, setHealth] = useState(null);

  useEffect(() => {
    async function load() {
      try {
        const h = await apiGet("/api/health");
        setHealth(h);
      } catch (e) {
        console.error(e);
      }
    }
    load();
  }, []);

  const showEmpty = health === null;

  return (
    <section style={{ padding: "2rem" }}>
      {showEmpty ? (
        <EmptyState
          title="Settings"
          description="Unable to reach the backend. Check that the server is running and the network is available."
        />
      ) : (
        <>
          <h2>Settings</h2>
          <Card title="Application Health">
            <table>
              <tbody>
                <tr><td>Status</td><td>{health.status}</td></tr>
                <tr><td>Application</td><td>{health.application}</td></tr>
                <tr><td>API version</td><td>{health.api_version}</td></tr>
                <tr><td>Database</td><td>{health.database_status}</td></tr>
              </tbody>
            </table>
          </Card>

          <Card title="Info">
            <p>Backend URL: <code>{BACKEND_URL}</code></p>
            <p>Frontend mode: {import.meta.env.MODE}</p>
          </Card>
        </>
      )}
    </section>
  );
}