import React, { useState } from "react";
import "./Inspect.css";

const API_BASE = "http://127.0.0.1:5000"; // same as backend

export default function Inspect() {
  const [assetId, setAssetId] = useState("");
  const [actorRole, setActorRole] = useState("manufacturer");
  const [stage, setStage] = useState("incoming_inspection");
  const [imageFile, setImageFile] = useState(null);
  const [preview, setPreview] = useState(null);

  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    setImageFile(file || null);
    setResult(null);
    setError("");

    if (file) {
      setPreview(URL.createObjectURL(file));
    } else {
      setPreview(null);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setResult(null);

    if (!imageFile) {
      setError("Please upload a PCB image.");
      return;
    }

    const formData = new FormData();
    formData.append("asset_id", assetId);
    formData.append("actor_role", actorRole);
    formData.append("stage", stage);
    formData.append("image", imageFile);

    try {
      setLoading(true);
      const res = await fetch(`${API_BASE}/inspect`, {
        method: "POST",
        body: formData,
      });
      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.error || "Request failed");
      }

      setResult(data);
    } catch (err) {
      setError(err.message || "Something went wrong");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="inspect-container">
      <h2 className="inspect-title">Quality Inspection</h2>

      {/* Form + Preview side-by-side */}
      <div className="inspect-layout">
        {/* LEFT: Form */}
        <form onSubmit={handleSubmit} className="inspect-form">
          <div className="form-group">
            <label htmlFor="assetId">Asset ID</label>
            <input
              id="assetId"
              type="text"
              value={assetId}
              onChange={(e) => setAssetId(e.target.value)}
              placeholder="e.g. PCB_0001"
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="actorRole">Actor Role</label>
            <select
              id="actorRole"
              value={actorRole}
              onChange={(e) => setActorRole(e.target.value)}
            >
              <option value="manufacturer">Manufacturer</option>
              <option value="supplier">Supplier</option>
              <option value="auditor">Auditor</option>
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="stage">Stage</label>
            <select
              id="stage"
              value={stage}
              onChange={(e) => setStage(e.target.value)}
            >
              <option value="incoming_inspection">Incoming Inspection</option>
              <option value="production">Production</option>
              <option value="outgoing_inspection">Outgoing Inspection</option>
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="pcbImage">PCB Image</label>
            <input
              id="pcbImage"
              type="file"
              accept="image/*"
              onChange={handleFileChange}
              required
            />
          </div>

          <button type="submit" className="inspect-btn" disabled={loading}>
            {loading ? "Running Inspection..." : "Run Inspection"}
          </button>

          {error && <p className="inspect-error">{error}</p>}
        </form>

        {/* RIGHT: Image preview */}
        {preview && (
          <div className="preview-box">
            <h3 className="preview-title">Preview</h3>
            <img src={preview} alt="PCB preview" />
          </div>
        )}
      </div>

      {/* RESULT CARD */}
      {result && (
        <div className="result-box">
          <h3 className="result-title">Inspection Result</h3>

          <div className="result-section">
            <h4>Model Output</h4>
            <div className="result-row">
              <span>Status</span>
              <span>{result.model_output.status}</span>
            </div>
            <div className="result-row">
              <span>Defect Type</span>
              <span>{result.model_output.defect_type || "None"}</span>
            </div>
            <div className="result-row">
              <span>Confidence</span>
                <strong>
                  {(result.model_output.confidence * 100).toFixed(2)}%
                </strong>
            </div>
          </div>

          <div className="result-section">
            <h4>Asset State</h4>
            <div className="result-row">
              <span>Asset ID</span>
              <span>{result.asset.asset_id}</span>
            </div>
            <div className="result-row">
              <span>Current Stage</span>
              <span>{result.asset.current_stage}</span>
            </div>
            <div className="result-row">
              <span>Health Score</span>
              <span>{result.asset.health_score}</span>
            </div>
          </div>

          <div className="result-section">
            <h4>Blockchain</h4>
            <div className="result-row">
              <span>Block ID</span>
              <span>{result.blockchain.block_id}</span>
            </div>
            <div className="result-row">
              <span>Block Hash</span>
              <span className="hash-text">
                {result.blockchain.block_hash}
              </span>
            </div>
            <div className="result-row">
              <span>Prev Hash</span>
              <span className="hash-text">
                {result.blockchain.prev_hash}
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
