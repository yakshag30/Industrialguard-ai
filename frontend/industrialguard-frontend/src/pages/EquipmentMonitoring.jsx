import React, { useState, useEffect } from "react";
import { apiGet } from "../apiService";
import Card from "../components/Card";
import EmptyState from "../components/EmptyState";

export default function EquipmentMonitoring() {
  const [readings, setReadings] = useState([]);
  const [equipments, setEquipments] = useState([]);

  useEffect(() => {
    async function load() {
      try {
        const rs = await apiGet("/api/sensor-readings?limit=10");
        setReadings(rs.readings || []);
        const eq = await apiGet("/api/equipment");
        setEquipments(eq.equipment || []);
      } catch (e) {
        console.error(e);
      }
    }
    load();
  }, []);

  const hasData = readings.length > 0 || equipments.length > 0;

  return (
    <section style={{ padding: "2rem" }}>
      {hasData ? (
        <>
          <h2>Equipment Monitoring</h2>
          <Card title="Equipment Registry">
            {equipments.length === 0 ? (
              <p>No equipment records.</p>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Name</th>
                    <th>Type</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {equipments.map((e) => (
                    <tr key={e.equipment_id}>
                      <td>{e.equipment_id}</td>
                      <td>{e.equipment_name}</td>
                      <td>{e.equipment_type}</td>
                      <td>
                        <span className={`badge ${e.operating_status === "healthy" ? "badge-green" : "badge-amber"}`}>
                          {e.operating_status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>
          <Card title="Recent Sensor Readings">
            {readings.length === 0 ? (
              <p>No readings available.</p>
            ) : (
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
            )}
          </Card>
        </>
      ) : (
        <EmptyState
          title="Equipment Monitoring"
          description="No equipment or sensor data available. The backend may still be initializing."
        />
      )}
    </section>
  );
}