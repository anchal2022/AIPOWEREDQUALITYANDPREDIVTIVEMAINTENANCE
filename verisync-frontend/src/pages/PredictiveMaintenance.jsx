// src/pages/PredictiveMaintenance.jsx
import React, { useState } from "react";
import "./PredictiveMaintenance.css";
import { predictMaintenance } from "../api";

function PredictiveMaintenance() {
  const [form, setForm] = useState({
    ambient_temp: "",
    reflow_temp: "",
    conveyor_speed: "",
    motor_load: "",
    nozzle_wear: "",
    line_type: "L"
  });

  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async () => {
    const {
      ambient_temp,
      reflow_temp,
      conveyor_speed,
      motor_load,
      nozzle_wear,
      line_type
    } = form;

    if (
      !ambient_temp ||
      !reflow_temp ||
      !conveyor_speed ||
      !motor_load ||
      !nozzle_wear
    ) {
      alert("Please fill all fields.");
      return;
    }

    setLoading(true);
    setResult(null);

    try {
      const body = {
        ambient_temp: parseFloat(ambient_temp),
        reflow_temp: parseFloat(reflow_temp),
        conveyor_speed: parseFloat(conveyor_speed),
        motor_load: parseFloat(motor_load),
        nozzle_wear: parseFloat(nozzle_wear),
        line_type
      };

      const res = await predictMaintenance(body);
      setResult(res.data.output);
    } catch (err) {
      console.error(err);
      alert("Predictive maintenance API failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="pm-container">
      <h2 className="pm-title">Predictive Maintenance</h2>

      <div className="pm-layout">
        {/* Form */}
        <div className="pm-form">
          <div className="pm-group">
            <label>Ambient Temperature (°C)</label>
            <input
              type="number"
              name="ambient_temp"
              value={form.ambient_temp}
              onChange={handleChange}
            />
          </div>

          <div className="pm-group">
            <label>Reflow Temperature (°C)</label>
            <input
              type="number"
              name="reflow_temp"
              value={form.reflow_temp}
              onChange={handleChange}
            />
          </div>

          <div className="pm-group">
            <label>Conveyor Speed</label>
            <input
              type="number"
              name="conveyor_speed"
              value={form.conveyor_speed}
              onChange={handleChange}
            />
          </div>

          <div className="pm-group">
            <label>Motor Load</label>
            <input
              type="number"
              name="motor_load"
              value={form.motor_load}
              onChange={handleChange}
            />
          </div>

          <div className="pm-group">
            <label>Nozzle Wear</label>
            <input
              type="number"
              name="nozzle_wear"
              value={form.nozzle_wear}
              onChange={handleChange}
            />
          </div>

          <div className="pm-group">
            <label>Line Type</label>
            <select name="line_type" value={form.line_type} onChange={handleChange}>
              <option value="L">Low (L)</option>
              <option value="M">Medium (M)</option>
              <option value="H">High (H)</option>
            </select>
          </div>

          <button className="pm-btn" onClick={handleSubmit} disabled={loading}>
            {loading ? "Predicting..." : "Run Prediction"}
          </button>
        </div>

        {/* Result */}
        <div className="pm-result">
          <h3>Prediction Result</h3>

          {!result && (
            <p className="pm-placeholder">
              Enter parameters and run prediction to see risk and health score.
            </p>
          )}

          {result && (
            <>
              <div className="pm-row">
                <span>Failure Probability:</span>
                <strong>{result.failure_probability}</strong>
              </div>
              <div className="pm-row">
                <span>Failure Predicted (0/1):</span>
                <strong>{result.failure_predicted}</strong>
              </div>
              <div className="pm-row">
                <span>Risk Label:</span>
                <strong>{result.risk_label}</strong>
              </div>
              <div className="pm-row">
                <span>Health Score:</span>
                <strong>{result.health_score}</strong>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export default PredictiveMaintenance;
