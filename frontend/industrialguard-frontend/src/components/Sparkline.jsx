import React from "react";

const Sparkline = ({ points, width = 300, height = 60 }) => {
  if (!points || points.length < 2) return null;
  const values = points.map((p) => (typeof p === "number" ? p : p.value));
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const xStep = (width - 40) / (values.length - 1);
  const polylinePoints = values
    .map((v, i) => {
      const x = 20 + i * xStep;
      const y = height - 10 - ((v - min) / range) * (height - 20);
      return `${x},${y}`;
    })
    .join(" ");

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{ maxWidth: "100%", height: "auto" }}>
      <polyline
        points={polylinePoints}
        fill="none"
        stroke="var(--primary)"
        strokeWidth={2}
      />
    </svg>
  );
};

export default Sparkline;