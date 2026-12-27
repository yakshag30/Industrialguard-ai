import { lazy, Suspense, useEffect, useState } from "react";
import { BrowserRouter, Routes, Route, NavLink, useLocation } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import "./index.css";

import Overview from "./pages/Overview";
import EquipmentMonitoring from "./pages/EquipmentMonitoring";
import FailurePrediction from "./pages/FailurePrediction";
import FailureModeAnalysis from "./pages/FailureModeAnalysis";
import AnomalyDetection from "./pages/AnomalyDetection";
import MaintenanceRecommendations from "./pages/MaintenanceRecommendations";
import LiveSensorMonitoring from "./pages/LiveSensorMonitoring";
import AnalyticsReports from "./pages/AnalyticsReports";
import DatasetMLModels from "./pages/DatasetMLModels";
import Settings from "./pages/Settings";
import { apiGet } from "./apiService";

// Lazy-load the 3D scene so it is only downloaded when the Digital Twin page opens.
const Machine3D = lazy(() => import("./Machine3D"));

// 11 navigation items
const NavLinks = [
  { path: "/",          label: "Overview" },
  { path: "/digital-twin", label: "Industrial Digital Twin" },
  { path: "/equipment", label: "Equipment Monitoring" },
  { path: "/failure-prediction", label: "Failure Prediction" },
  { path: "/failure-mode", label: "Failure Mode Analysis" },
  { path: "/anomaly-detection", label: "Anomaly Detection" },
  { path: "/maintenance", label: "Maintenance Recommendations" },
  { path: "/live-sensor", label: "Live Sensor Monitoring" },
  { path: "/analytics", label: "Analytics & Reports" },
  { path: "/dataset", label: "Dataset & ML Models" },
  { path: "/settings", label: "Settings" },
];

function Sidebar({ open, onNavigate }) {
  return (
    <motion.nav
      className="sidebar"
      initial={false}
      animate={{ x: open ? 0 : -260 }}
      transition={{ duration: 0.25, ease: "easeInOut" }}
    >
      <h2>IndustrialGuard AI</h2>
      <nav>
        <ul>
          {NavLinks.map((link) => (
            <li key={link.path}>
              <NavLink
                to={link.path}
                end={link.path === "/"}
                className={({ isActive }) =>
                  `sidebar-nav-link${isActive ? " active" : ""}`
                }
                onClick={onNavigate}
              >
                {link.label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </motion.nav>
  );
}

function Header({ onToggle, backendOnline }) {
  return (
    <header className="header">
      <h1>IndustrialGuard AI</h1>
      <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
        <button
          onClick={onToggle}
          aria-label="Toggle navigation"
          style={{
            background: "none",
            border: "none",
            fontSize: "1.2rem",
            cursor: "pointer",
          }}
        >
          ☰
        </button>
        <span
          style={{
            width: "10px", height: "10px",
            background: backendOnline ? "#4caf50" : "#f44336",
            borderRadius: "50%",
          }}
        ></span>
        <span style={{ fontSize: "0.85rem", color: "#555" }}>
          {backendOnline ? "Online" : "Offline"}
        </span>
      </div>
    </header>
  );
}

function AlertBanner({ onClose }) {
  return (
    <motion.div
      className="card"
      role="alert"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: 20 }}
      transition={{ duration: 0.3 }}
      style={{
        position: "fixed",
        bottom: "1rem",
        left: "50%",
        x: "-50%",
        background: "#ffe5e5",
        color: "#c53030",
        padding: "0.75rem 1.5rem",
        borderRadius: "6px",
        boxShadow: "0 2px 6px rgba(0,0,0,0.15)",
        zIndex: 1000,
      }}
    >
      <span style={{ marginRight: "0.5rem" }}>⚠️</span>
      <span>Backend health check failed. Some features may be limited.</span>
      <button
        onClick={onClose}
        aria-label="Close alert"
        style={{
          background: "none",
          border: "none",
          color: "inherit",
          cursor: "pointer",
          marginLeft: "1rem",
        }}
      >
        ✕
      </button>
    </motion.div>
  );
}

function DigitalTwinPage() {
  return (
    <section style={{ padding: "2rem" }}>
      <h2>Industrial Digital Twin</h2>
      <p style={{ color: "var(--text-muted)", marginTop: 0 }}>
        Interactive 3D machine view. Drag to rotate the view, scroll to zoom.
        The machine block turns unless your system requests reduced motion.
      </p>
      <Suspense
        fallback={
          <div className="card empty">
            <p>Loading 3D view…</p>
          </div>
        }
      >
        <Machine3D />
      </Suspense>
    </section>
  );
}

const Page = ({ children }) => (
  <motion.main
    className="page"
    initial={{ opacity: 0, y: 14 }}
    animate={{ opacity: 1, y: 0 }}
    exit={{ opacity: 0, y: -10 }}
    transition={{ duration: 0.25, ease: "easeOut" }}
  >
    {children}
  </motion.main>
);

function AnimatedRoutes() {
  const location = useLocation();
  return (
    <AnimatePresence mode="wait" initial={false}>
      <Routes location={location} key={location.pathname}>
        <Route path="/" element={<Page><Overview /></Page>} />
        <Route path="/digital-twin" element={<Page><DigitalTwinPage /></Page>} />
        <Route path="/equipment" element={<Page><EquipmentMonitoring /></Page>} />
        <Route path="/failure-prediction" element={<Page><FailurePrediction /></Page>} />
        <Route path="/failure-mode" element={<Page><FailureModeAnalysis /></Page>} />
        <Route path="/anomaly-detection" element={<Page><AnomalyDetection /></Page>} />
        <Route path="/maintenance" element={<Page><MaintenanceRecommendations /></Page>} />
        <Route path="/live-sensor" element={<Page><LiveSensorMonitoring /></Page>} />
        <Route path="/analytics" element={<Page><AnalyticsReports /></Page>} />
        <Route path="/dataset" element={<Page><DatasetMLModels /></Page>} />
        <Route path="/settings" element={<Page><Settings /></Page>} />
        <Route path="*" element={<Page><Overview /></Page>} />
      </Routes>
    </AnimatePresence>
  );
}

function useIsMobile() {
  const [isMobile, setIsMobile] = useState(() => window.innerWidth < 900);
  useEffect(() => {
    const onResize = () => setIsMobile(window.innerWidth < 900);
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);
  return isMobile;
}

export default function App() {
  const isMobile = useIsMobile();
  const [sidebarOpen, setSidebarOpen] = useState(() => window.innerWidth >= 900);
  const [backendOnline, setBackendOnline] = useState(false);
  const [showAlert, setShowAlert] = useState(false);

  // On small screens the sidebar is an overlay; start it closed and keep content full width.
  useEffect(() => {
    setSidebarOpen(!isMobile);
  }, [isMobile]);

  useEffect(() => {
    let timer;
    let cancelled = false;
    const check = async () => {
      try {
        await apiGet("/api/health");
        if (cancelled) return;
        setBackendOnline(true);
        setShowAlert(false);
      } catch {
        if (cancelled) return;
        setBackendOnline(false);
        setShowAlert(true);
        timer = setTimeout(() => setShowAlert(false), 5000);
      }
    };
    check();
    const interval = setInterval(check, 30000);
    return () => {
      cancelled = true;
      clearInterval(interval);
      clearTimeout(timer);
    };
  }, []);

  return (
    <BrowserRouter>
      <Sidebar open={sidebarOpen} onNavigate={() => isMobile && setSidebarOpen(false)} />
      {isMobile && sidebarOpen && (
        <div
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(0, 31, 63, 0.35)",
            zIndex: 25,
          }}
        />
      )}
      <div
        style={{
          marginLeft: !isMobile && sidebarOpen ? 260 : 0,
          transition: "margin-left 0.25s ease",
        }}
      >
        <Header
          onToggle={() => setSidebarOpen((o) => !o)}
          backendOnline={backendOnline}
        />
        <AnimatedRoutes />
      </div>
      <AnimatePresence>
        {showAlert && <AlertBanner onClose={() => setShowAlert(false)} />}
      </AnimatePresence>
    </BrowserRouter>
  );
}
