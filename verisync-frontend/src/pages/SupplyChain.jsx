// src/pages/SupplyChain.jsx
import React, { useState } from "react";
import "./SupplyChain.css";

const API_BASE = "http://127.0.0.1:5000"; // same as Flask backend

function SupplyChain() {
  const [assetId, setAssetId] = useState("");
  const [asset, setAsset] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSearch = async () => {
    if (!assetId) {
      setError("Please enter an Asset ID.");
      setAsset(null);
      return;
    }

    setLoading(true);
    setAsset(null);
    setError("");

    try {
      const res = await fetch(`${API_BASE}/assets/${assetId}`);
      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.error || "Asset not found");
      }

      setAsset(data);
    } catch (err) {
      console.error(err);
      setError(err.message || "Backend error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="sc-container">
      <h2 className="sc-title">Supply Chain History</h2>

      {/* Search box */}
      <div className="sc-search">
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

      {error && <p className="sc-error">{error}</p>}

      {/* Result box */}
      {asset && (
        <div className="sc-summary">
          <h3>Asset Snapshot</h3>

          <div className="sc-row">
            <span>Asset ID:</span>
            <strong>{asset.asset_id}</strong>
          </div>
          <div className="sc-row">
            <span>Current Stage:</span>
            <strong>{asset.current_stage}</strong>
          </div>
          <div className="sc-row">
            <span>Current Status:</span>
            <strong>{asset.current_status}</strong>
          </div>
          <div className="sc-row">
            <span>Last Actor:</span>
            <strong>{asset.last_actor}</strong>
          </div>
          <div className="sc-row">
            <span>Health Score:</span>
            <strong>{asset.health_score}</strong>
          </div>
          <div className="sc-row">
            <span>Last Updated:</span>
            <strong>{asset.last_updated}</strong>
          </div>

          <hr />

          <h3>Inspection Timeline</h3>
          <div className="sc-history">
            {asset.history.length === 0 ? (
              <p>No inspections recorded yet.</p>
            ) : (
              asset.history.map((h) => (
                <div key={h.id} className="sc-card">
                  <p>
                    <strong>Actor:</strong> {h.actor_role}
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
                    <strong>Health Score:</strong> {h.health_score}
                  </p>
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

export default SupplyChain;
