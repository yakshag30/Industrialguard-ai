import { motion } from "framer-motion";
import React from "react";

const Card = ({
  title,
  children,
  className,
  animate = true,
}) => (
  <motion.div
    className={`card ${className || ""}`}
    initial={{ opacity: 0, y: 10 }}
    animate={{
      opacity: 1,
      y: 0,
      transition: { duration: 0.3, type: "spring" },
    }}
  >
    <h3>{title}</h3>
    <div>{children}</div>
  </motion.div>
);

export default Card;