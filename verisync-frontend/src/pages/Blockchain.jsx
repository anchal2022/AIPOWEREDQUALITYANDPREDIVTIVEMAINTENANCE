// src/pages/Blockchain.jsx
import React, { useState } from "react";
import "./Blockchain.css";
import axios from "axios";

const API_BASE = "http://127.0.0.1:5000";

function Blockchain() {
  const [chain, setChain] = useState([]);
  const [assetId, setAssetId] = useState("");
  const [verifyResult, setVerifyResult] = useState(null);

  const fetchFullChain = async () => {
    try {
      const res = await axios.get(`${API_BASE}/blockchain`);
      setChain(res.data.chain);
    } catch (err) {
      alert("Could not fetch blockchain.");
    }
  };

  const fetchByAsset = async () => {
    if (!assetId) {
      alert("Enter asset ID!");
      return;
    }

    try {
      const res = await axios.get(`${API_BASE}/blockchain/${assetId}`);
      setChain(res.data.chain);
    } catch (err) {
      alert("No blockchain data for this asset.");
    }
  };

  const verifyChain = async () => {
    try {
      const res = await axios.get(`${API_BASE}/verify_blockchain`);
      setVerifyResult(res.data);
    } catch (err) {
      alert("Verification failed.");
    }
  };

  return (
    <div className="page-container">   {/* ⭐⭐ MOST IMPORTANT FIX ⭐⭐ */}
      <div className="bc-container">
        <h2 className="bc-title">Blockchain Explorer</h2>

        <div className="bc-actions">
          <button onClick={fetchFullChain}>Load Full Blockchain</button>

          <input
            type="text"
            placeholder="Enter Asset ID"
            value={assetId}
            onChange={(e) => setAssetId(e.target.value)}
          />

          <button onClick={fetchByAsset}>Search Asset</button>

          <button className="verify-btn" onClick={verifyChain}>
            Verify Chain Integrity
          </button>
        </div>

        {verifyResult && (
          <div className="verify-box">
            <h3>Verification Result</h3>
            <p>
              <strong>Status:</strong>{" "}
              {verifyResult.valid ? "VALID ✔" : "INVALID ❌"}
            </p>

            <p><strong>Length:</strong> {verifyResult.length}</p>

            {verifyResult.failed_block_id && (
              <p>
                <strong>Failed Block ID:</strong> {verifyResult.failed_block_id}
              </p>
            )}
          </div>
        )}

        {chain.length > 0 && (
          <div className="bc-table-box">
            <h3>Blockchain Data</h3>

            <table className="bc-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Asset ID</th>
                  <th>Prev Hash</th>
                  <th>Block Hash</th>
                  <th>Twin Hash</th>
                  <th>Created At</th>
                </tr>
              </thead>

              <tbody>
                {chain.map((b) => (
                  <tr key={b.id}>
                    <td>{b.id}</td>
                    <td>{b.asset_id}</td>
                    <td className="hash-cell">{b.prev_hash}</td>
                    <td className="hash-cell">{b.block_hash}</td>
                    <td className="hash-cell">{b.twin_hash}</td>
                    <td>{b.created_at}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {chain.length === 0 && (
          <p className="no-data">No blockchain data loaded yet.</p>
        )}
      </div>
    </div>
  );
}

export default Blockchain;
