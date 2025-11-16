// src/pages/Analytics.jsx
import React from "react";
import "./Analytics.css";

import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Tooltip,
  Legend
} from "chart.js";
import { Line, Bar, Pie } from "react-chartjs-2";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Tooltip,
  Legend
);

function Analytics() {

  // ---------------------
  // Dummy analytics data
  // (You can replace with live backend later)
  // ---------------------

  const weeklyDefects = {
    labels: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
    datasets: [
      {
        label: "Defects",
        data: [3, 2, 4, 1, 5, 3],
        borderColor: "#2563eb",
        tension: 0.4
      }
    ]
  };

  const productionTrend = {
    labels: ["Week 1", "Week 2", "Week 3", "Week 4"],
    datasets: [
      {
        label: "Units Produced",
        data: [120, 150, 170, 160],
        backgroundColor: "#60a5fa"
      }
    ]
  };

  const actorDistribution = {
    labels: ["Manufacturer", "Supplier", "Auditor"],
    datasets: [
      {
        data: [40, 25, 10],
        backgroundColor: ["#3b82f6", "#10b981", "#f59e0b"]
      }
    ]
  };

  const stageDist = {
    labels: ["Incoming", "Production", "Outgoing"],
    datasets: [
      {
        label: "Count",
        data: [20, 35, 15],
        backgroundColor: ["#93c5fd", "#60a5fa", "#3b82f6"]
      }
    ]
  };

  return (
    <div className="analytics-container">

      <h2 className="page-title">Analytics & Insights</h2>

      {/* Row 1: Line charts */}
      <div className="analytics-grid">

        <div className="analytics-card">
          <h3>Weekly Defect Trend</h3>
          <Line data={weeklyDefects} />
        </div>

        <div className="analytics-card">
          <h3>Production Trend</h3>
          <Bar data={productionTrend} />
        </div>

      </div>

      {/* Row 2: Pie + Bar */}
      <div className="analytics-grid">

        <div className="analytics-card">
          <h3>Actor-wise Distribution</h3>
          <Pie data={actorDistribution} />
        </div>

        <div className="analytics-card">
          <h3>Stage-wise Inspection Count</h3>
          <Bar data={stageDist} />
        </div>
        
      </div>

    </div>
  );
}

export default Analytics;
