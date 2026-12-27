import { useState, useEffect } from "react";
import { apiGet } from "../apiService";

export const DatasetManagement = () => {
  const [sections, setSections] = useState({
    upload: { loading: false, error: null },
    overview: { data: null, loading: true, error: null },
    quality: { data: null, loading: true, error: null },
    failure: { data: null, loading: true, error: null },
    sensor: { data: null, loading: true, error: null },
  });

  const loadOverview = async () => {
    setSections((s) => ({ ...s, overview: { loading: true, error: null } }));
    try {
      const data = await apiGet("/api/dataset/status/1"); // placeholder id
      setSections((s) => ({ ...s, overview: { data, loading: false } }));
    } catch (e) {
      setSections((s) => ({ ...s, overview: { loading: false, error: e.message } }));
    }
  };

  const loadQuality = async () => {
    setSections((s) => ({ ...s, quality: { loading: true, error: null } }));
    try {
      const data = await apiGet("/api/dataset/validation/1");
      setSections((s) => ({ ...s, quality: { data, loading: false } }));
    } catch (e) {
      setSections((s) => ({ ...s, quality: { loading: false, error: e.message } }));
    }
  };

  const loadFailure = async () => {
    setSections((s) => ({ ...s, failure: { loading: true, error: null } }));
    try {
      const data = await apiGet("/api/dataset/failure-distribution/1");
      setSections((s) => ({ ...s, failure: { data, loading: false } }));
    } catch (e) {
      setSections((s) => ({ ...s, failure: { loading: false, error: e.message } }));
    }
  };

  const loadSensor = async () => {
    setSections((s) => ({ ...s, sensor: { loading: true, error: null } }));
    try {
      const data = await apiGet("/api/sensor-readings?equipment_id=1");
      setSections((s) => ({ ...s, sensor: { data, loading: false } }));
    } catch (e) {
      setSections((s) => ({ ...s, sensor: { loading: false, error: e.message } }));
    }
  };

  useEffect(() => {
    loadOverview();
    loadQuality();
    loadFailure();
    loadSensor();
  }, []);

  return (
    <div className="dataset-management">
      <h2>Dataset Management</h2>

      {/* Upload section */}
      <section>
        <h3>Upload CSV</h3>
        <input type="file" accept=".csv" onChange={(e) => {
          // TODO: implement upload via backend route /api/dataset/upload
          alert("Upload not fully implemented yet");
        }} />
      </section>

      {/* Overview */}
      <section>
        <h3>Overview</h3>
        {sections.overview.loading ? <p>Loading…</p> : sections.overview.error ? <p style={{color:"red"}}>{sections.overview.error}</p> : <pre>{JSON.stringify(sections.overview.data, null, 2)}</pre>}
      </section>

      {/* Quality */}
      <section>
        <h3>Quality Check</h3>
        {sections.quality.loading ? <p>Loading…</p> : sections.quality.error ? <p style={{color:"red"}}>{sections.quality.error}</p> : <pre>{JSON.stringify(sections.quality.data, null, 2)}</pre>}
      </section>

      {/* Failure distribution */}
      <section>
        <h3>Failure Distribution</h3>
        {sections.failure.loading ? <p>Loading…</p> : sections.failure.error ? <p style={{color:"red"}}>{sections.failure.error}</p> : <pre>{JSON.stringify(sections.failure.data, null, 2)}</pre>}
      </section>

      {/* Sensor readings */}
      <section>
        <h3>Latest Sensor Readings</h3>
        {sections.sensor.loading ? <p>Loading…</p> : sections.sensor.error ? <p style={{color:"red"}}>{sections.sensor.error}</p> : <pre>{JSON.stringify(sections.sensor.data, null, 2)}</pre>}
      </section>
    </div>
  );
};