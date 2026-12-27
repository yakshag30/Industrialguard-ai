import React from "react";

const EmptyState = ({ title, description }) => (
  <div className="empty">
    <h3>{title}</h3>
    <p>{description}</p>
  </div>
);

export default EmptyState;