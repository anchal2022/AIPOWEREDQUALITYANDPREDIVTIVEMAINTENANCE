// src/components/navbar.jsx
import React from "react";
import { useLocation } from "react-router-dom";
import "./navbar.css";

const TITLE_MAP = {
  "/inspect": "Quality Inspection",
  "/supply-chain": "Supply Chain History",
  "/twin": "Digital Twin Explorer",
  "/blockchain": "Blockchain Explorer",
  "/maintenance": "Predictive Maintenance",
  "/analytics": "Analytics",
  "/": "VeriSync Dashboard",
};

function Navbar() {
  const location = useLocation();
  const path = location.pathname;
  const title = TITLE_MAP[path] || "VeriSync Dashboard";

  return (
    <header className="topbar">
      <div className="topbar-left">
        <h1 className="topbar-title">{title}</h1>
        <span className="topbar-subtitle">
          AI · Digital Twin · Blockchain · Quality Assurance
        </span>
      </div>

      <div className="topbar-right">
        <span className="topbar-icon">🌙</span>
        <span className="topbar-icon">🔔</span>

        <div className="topbar-user">
          <div className="user-avatar">MA</div>
          <div className="user-info">
            <div className="user-name">Manufacturer</div>
          </div>
        </div>
      </div>
    </header>
  );
}

export default Navbar;
