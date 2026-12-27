import React from "react";

const Gauge = ({ value, min = 0, max = 100, size = 150 }) => {
  const clamped = Math.min(Math.max(value, min), max);
  const percent = ((clamped - min) / (max - min)) * 100;
  const radius = size / 2 - 10;
  const strokeWidth = 10;
  const dashArray = `${2 * Math.PI * radius}`;
  const dashOffset = `${(100 - percent) / 100 * dashArray}`;

  return (
    <svg width={size} height={size} viewBox="0 0 100 100">
      <circle
        cx="50"
        cy="50"
        r={radius}
        fill="none"
        stroke="var(--border)"
        strokeWidth={strokeWidth}
        transform="rotate(-90 50 50)"
      />
      <circle
        cx="50"
        cy="50"
        r={radius}
        fill="none"
        stroke="var(--primary)"
        strokeWidth={strokeWidth}
        strokeDasharray={dashArray}
        strokeDashoffset={dashOffset}
        transform="rotate(-90 50 50)"
      />
      <text
        x="50"
        y="50"
        dominantBaseline="middle"
        textAnchor="middle"
        fontSize={48}
        fill="var(--text)"
      >
        {clamped}
      </text>
    </svg>
  );
};

export default Gauge;