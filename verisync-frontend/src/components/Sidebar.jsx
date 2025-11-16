// src/components/Sidebar.jsx
import React from "react";
import { NavLink } from "react-router-dom";
import "./Sidebar.css";

function Sidebar() {
  // helper to attach "active" class for current route
  const linkClass = ({ isActive }) =>
    "sidebar-item" + (isActive ? " active" : "");

  return (
    <div className="sidebar">
      {/* Logo + App name */}
      <div className="sidebar-header">
        <img
          src="src/assets/logo.jpg"
          alt="VeriSync logo"
          className="sidebar-logo"
        />
        <h2 className="sidebar-title">VeriSync</h2>
      </div>

      {/* FINAL MENU – only your 5 core features */}
      <nav className="sidebar-menu">
        {/* 1. Quality Inspection */}
        <NavLink to="/inspect" className={linkClass}>
          <span className="icon">🧪</span>
          <span>Quality Inspection</span>
        </NavLink>

        {/* 2. Supply Chain History */}
        <NavLink to="/supply-chain" className={linkClass}>
          <span className="icon">📦</span>
          <span>Supply Chain History</span>
        </NavLink>

        {/* 3. Digital Twin Explorer */}
        <NavLink to="/twin" className={linkClass}>
          <span className="icon">🧬</span>
          <span>Digital Twin Explorer</span>
        </NavLink>

        {/* 4. Blockchain Explorer */}
        <NavLink to="/blockchain" className={linkClass}>
          <span className="icon">⛓️</span>
          <span>Blockchain Explorer</span>
        </NavLink>

        {/* 5. Predictive Maintenance */}
        <NavLink to="/maintenance" className={linkClass}>
          <span className="icon">⚙️</span>
          <span>Predictive Maintenance</span>
        </NavLink>

        {/* (Optional) Analytics – only if you want */}
        {/* 
        <NavLink to="/analytics" className={linkClass}>
          <span className="icon">📈</span>
          <span>Analytics</span>
        </NavLink>
        */}
      </nav>
    </div>
  );
}

export default Sidebar;
