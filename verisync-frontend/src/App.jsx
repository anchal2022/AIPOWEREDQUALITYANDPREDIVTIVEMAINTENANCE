// src/App.jsx
import React from "react";
import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";

import Sidebar from "./components/Sidebar";
import Navbar from "./components/navbar"; // file name navbar.jsx hi rahe

import Inspect from "./pages/inspect";
import SupplyChain from "./pages/SupplyChain";
import TwinExplorer from "./pages/TwinExplorer";
import Blockchain from "./pages/Blockchain";
import PredictiveMaintenance from "./pages/PredictiveMaintenance";
import Analytics from "./pages/Analytics"; // optional

import "./App.css";

function App() {
  return (
    <Router>
      <div className="app-shell">
        {/* LEFT: Sidebar */}
        <Sidebar />

        {/* RIGHT: Navbar + Page content */}
        <div className="app-main">
          <Navbar />
          <div className="app-content">
            <Routes>
              {/* default route → Quality Inspection */}
              <Route path="/" element={<Navigate to="/inspect" replace />} />

              <Route path="/inspect" element={<Inspect />} />
              <Route path="/supply-chain" element={<SupplyChain />} />
              <Route path="/twin" element={<TwinExplorer />} />
              <Route path="/blockchain" element={<Blockchain />} />
              <Route path="/maintenance" element={<PredictiveMaintenance />} />
              <Route path="/analytics" element={<Analytics />} />
            </Routes>
          </div>
        </div>
      </div>
    </Router>
  );
}

export default App;
