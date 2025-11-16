// src/pages/TwinExplorer.jsx
import React, { useState } from "react";
import "./TwinExplorer.css";

const API_BASE = "http://127.0.0.1:5000"; // Flask backend

function TwinExplorer() {
  const [assetId, setAssetId] = useState("");
  const [twin, setTwin] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSearch = async () => {
    if (!assetId) {
      setError("Please enter an Asset ID.");
      setTwin(null);
      return;
    }

    setLoading(true);
    setTwin(null);
    setError("");

    try {
      const res = await fetch(`${API_BASE}/twin/${assetId}`);
      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.error || "Digital twin not found");
      }

      setTwin(data);
    } catch (err) {
      console.error(err);
      setError(err.message || "Backend error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="twin-container">
      <h2 className="twin-title">Digital Twin Explorer</h2>

      {/* Search */}
      <div className="twin-search">
        <input
          type="text"
          placeholder="Enter Asset ID (e.g., PCB_001)"
          value={assetId}
          onChange={(e) => setAssetId(e.target.value)}
        />
        <button onClick={handleSearch} disabled={loading}>
          {loading ? "Loading..." : "Search"}
        </button>
      </div>

      {error && <p className="twin-error">{error}</p>}

      {/* Twin details */}
      {twin && (
        <div className="twin-box">
          <h3>Asset Details</h3>

          <div className="twin-row">
            <span>Asset ID:</span>
            <strong>{twin.asset_id}</strong>
          </div>
          <div className="twin-row">
            <span>Product Type:</span>
            <strong>{twin.product_type}</strong>
          </div>
          <div className="twin-row">
            <span>Status:</span>
            <strong>{twin.current.status}</strong>
          </div>
          <div className="twin-row">
            <span>Stage:</span>
            <strong>{twin.current.stage}</strong>
          </div>
          <div className="twin-row">
            <span>Last Actor:</span>
            <strong>{twin.current.last_actor}</strong>
          </div>
          <div className="twin-row">
            <span>Health Score:</span>
            <strong>{twin.current.health_score}</strong>
          </div>
          <div className="twin-row">
            <span>Last Updated:</span>
            <strong>{twin.current.last_updated}</strong>
          </div>
          <div className="twin-row twin-hash-row">
            <span>Twin Hash:</span>
            <span className="twin-hash">{twin.twin_hash}</span>
          </div>

          <hr />

          <h3>History</h3>
          <div className="history-list">
            {twin.history.length === 0 ? (
              <p>No history yet.</p>
            ) : (
              twin.history.map((h, idx) => (
                <div key={idx} className="history-card">
                  <p>
                    <strong>Role:</strong> {h.actor_role}
                  </p>
                  <p>
                    <strong>Stage:</strong> {h.stage}
                  </p>
                  <p>
                    <strong>Status:</strong> {h.status}
                  </p>
                  <p>
                    <strong>Defect:</strong> {h.defect_type || "None"}
                  </p>
                  <p>
                    <strong>Health Score:</strong> {h.health_score}</p>
                  <p>
                    <strong>Time:</strong> {h.time}
                  </p>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default TwinExplorer;
