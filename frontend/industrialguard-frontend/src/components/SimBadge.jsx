import React from "react";

const SimBadge = ({ source = "simulated" }) => (
  <span className={`badge badge-cyan`}> {source} </span>
);

export default SimBadge;