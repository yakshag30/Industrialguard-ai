import React from "react";

const DonutChart = ({ data = [], width = 200, height = 200 }) => {
  const total = data.reduce((sum, d) => sum + d.value, 0) || 1;
  const cx = width / 2;
  const cy = height / 2;
  const outer = Math.min(width, height) / 2 - 6;
  const inner = outer * 0.6;

  const point = (radius, angle) => [
    cx + radius * Math.cos(angle - Math.PI / 2),
    cy + radius * Math.sin(angle - Math.PI / 2),
  ];

  let current = 0;
  const slices = data.map((d, i) => {
    const start = current;
    const end = current + (d.value / total) * 2 * Math.PI;
    current = end;
    const largeArc = end - start > Math.PI ? 1 : 0;
    const [x1, y1] = point(outer, start);
    const [x2, y2] = point(outer, end);
    const [x3, y3] = point(inner, end);
    const [x4, y4] = point(inner, start);
    return (
      <path
        key={d.label ?? i}
        d={`M ${x1} ${y1} A ${outer} ${outer} 0 ${largeArc} 1 ${x2} ${y2} L ${x3} ${y3} A ${inner} ${inner} 0 ${largeArc} 0 ${x4} ${y4} Z`}
        fill={d.color || "#0051a5"}
      />
    );
  });

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Donut chart">
      {slices}
    </svg>
  );
};

export default DonutChart;
