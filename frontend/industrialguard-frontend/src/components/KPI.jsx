import React from "react";

const KPI = ({ label, value, status }) => (
  <div className="kpi">
    <span className="label">{label}</span>
    <span className="value">{value}</span>
    {status && (
      <span className={`badge badge-${status}`}>&nbsp;{status}</span>
    )}
  </div>
);

export default KPI;