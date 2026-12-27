import React from "react";

const BarChart = ({ data, height = 120, barHeight = 20 }) => {
  const max = Math.max(...data.map(d => d.value), 1);
  const barWidthPercent = data.map(d => (d.value / max) * 100);
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 4, height }}>
      {data.map((item, i) => (
        <div
          key={item.label}
          style={{
            display: "flex",
            alignItems: "center",
            gap: 8,
          }}
        >
          <span
            title={item.label}
            style={{
              flex: "0 0 140px",
              fontSize: "0.85rem",
              color: "var(--text-muted)",
              whiteSpace: "nowrap",
              overflow: "hidden",
              textOverflow: "ellipsis",
            }}
          >
            {item.label}
          </span>
          <div
            style={{
              flex: 1,
              height: barHeight,
              background: "var(--border)",
              borderRadius: 4,
              overflow: "hidden",
              marginLeft: 8,
            }}
          >
            <div
              style={{
                width: `${barWidthPercent[i]}%`,
                height: barHeight,
                background: "var(--primary)",
              }}
            ></div>
          </div>
          <span style={{ flex: "0 0 56px", textAlign: "right", fontSize: "0.85rem", color: "var(--text)" }}>{item.value}</span>
        </div>
      ))}
    </div>
  );
};

export default BarChart;